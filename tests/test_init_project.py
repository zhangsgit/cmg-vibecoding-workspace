"""新建工程入口的 Git 集成测试。"""

import os
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_vibe import Base, ROOT, git, isolate_git, vibe


@unittest.skipUnless(shutil.which("git"), "需要 git")
class InitProjectTest(Base):
    def setUp(self):
        super().setUp()
        isolate_git(self)
        self.template = self.tmp / "template"
        self.template.mkdir()
        git(self.template, "init", "-q", "-b", "main")
        self.write("template/src/__JAVA_PACKAGE_PATH__/App.java", "package __JAVA_PACKAGE__;\n")
        self.write("template/README.md", "# __PROJECT_NAME__\n")
        self.write("template/verify.py", "from pathlib import Path\n"
                   "assert Path('README.md').read_text() == '# demo-backend\\n'\n"
                   "Path('build-output').write_text('ok')\n")
        git(self.template, "add", ".")
        git(self.template, "commit", "-qm", "模板")
        self.commit = git(self.template, "rev-parse", "HEAD")
        self.frontend = self.tmp / "demo-frontend.git"
        self.backend = self.tmp / "demo-backend.git"
        for remote in (self.frontend, self.backend):
            git(self.tmp, "init", "-q", "--bare", "-b", "main", str(remote))
        self.local_front = self.tmp / "repos/demo-frontend"
        git(self.tmp, "clone", "-q", str(self.frontend), str(self.local_front))
        self.write("repos/demo-frontend/existing.txt", "原内容")
        git(self.local_front, "add", "existing.txt")
        git(self.local_front, "commit", "-qm", "既有前端")
        git(self.local_front, "push", "-q", "origin", "main")
        self.write("repos/demo-frontend/existing.txt", "本地改动")
        self.local_back = self.tmp / "repos/demo-backend"
        self.configure(f'"{sys.executable}" verify.py')
        self.prd()
        trd = self.trd(status="Approved", approvers=("技术",))
        text = vibe.set_meta(trd.read_text(encoding="utf-8"), "repos", "[demo-frontend, demo-backend]")
        trd.write_text(vibe.set_meta(text, "init_repos", f"[demo-backend@{self.commit}]"), encoding="utf-8")

    def configure(self, build_command):
        self.write("config/repositories.yaml", "repositories:\n"
                   f"  demo-frontend:\n    url: {self.frontend}\n    default_branch: main\n"
                   f"  demo-backend:\n    url: {self.backend}\n    default_branch: main\n"
                   f"    template_url: {self.template}\n    stack: Java 17\n"
                   f"    java_package: com.example.demo\n    build_command: '{build_command}'\n")

    def run_init(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp),
             "init-project", "TRD-001", *args], capture_output=True, text=True,
        )

    def test_signing_failure_still_creates_initial_project_commit(self):
        with patch.dict(os.environ, {
            "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "true",
            "GIT_CONFIG_KEY_1": "gpg.program", "GIT_CONFIG_VALUE_1": "false",
        }):
            result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("签名失败", result.stderr)
        self.assertEqual(git(self.local_back, "rev-list", "--count", "HEAD"), "1")
        self.assertNotIn("gpgsign", (self.local_back / ".git/config").read_text())

    def test_mixed_trd_initializes_only_empty_repo_and_can_retry(self):
        # 已有一个干净的空克隆也可以直接使用。
        git(self.tmp, "clone", "-q", str(self.backend), str(self.local_back))
        result = self.run_init("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.local_back / "README.md").exists())
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.local_back, "branch", "--show-current"), "main")
        self.assertEqual(git(self.local_back, "status", "--porcelain"), "")
        self.assertEqual(git(self.local_back, "rev-list", "--count", "HEAD"), "1")
        self.assertEqual((self.local_back / "src/com/example/demo/App.java").read_text(),
                         "package com.example.demo;\n")
        self.assertFalse((self.local_back / "build-output").exists())
        self.assertEqual(git(self.backend, "for-each-ref"), "")
        self.assertEqual((self.local_front / "existing.txt").read_text(), "本地改动")
        head = git(self.local_back, "rev-parse", "HEAD")
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.local_back, "rev-parse", "HEAD"), head)

    def test_task_readiness_only_waits_for_its_own_new_repos(self):
        for num, key in ((1, "demo-frontend"), (2, "demo-backend")):
            self.ticket(f"TASK-{num:03d}", repos=(key,), covers=(f"TD-001-{num:02d}",))
        self.assertEqual(vibe.gate(self.tmp, "TASK-001", ready=True), [])
        self.assertIn("尚未初始化", "\n".join(vibe.gate(self.tmp, "TASK-002", ready=True)))
        listed = subprocess.run([sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp),
                                 "tickets", "TRD-001"], capture_output=True, text=True, check=True).stdout
        self.assertIn("TASK-001 Todo 可开工", listed)
        self.assertIn("TASK-002 Todo 等待 demo-backend 尚未初始化", listed)
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(vibe.gate(self.tmp, "TASK-002", ready=True), [])

    def test_source_requirement_with_prd_filename_stays_an_input(self):
        self.write("docs/requirements/PRD-001-source.md", "# 原始需求\n")
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_nonempty_remote_and_failed_build_leave_target_unmodified(self):
        git(self.local_front, "push", "-q", str(self.backend), "HEAD:other")
        result = self.run_init()
        self.assertIn("远程仓库已有", result.stderr)
        self.assertFalse(self.local_back.exists())
        git(self.backend, "update-ref", "-d", "refs/heads/other")
        self.configure(f'"{sys.executable}" -c "raise SystemExit(1)"')
        result = self.run_init()
        self.assertIn("构建验证失败", result.stderr)
        self.assertFalse(self.local_back.exists())
        self.configure(f'"{sys.executable}" verify.py')
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.local_back, "rev-list", "--count", "HEAD"), "1")
