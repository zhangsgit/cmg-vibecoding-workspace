"""通过命令行验证新工作区初始化与重复执行。"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class InitWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.source = Path(temp.name) / "source"
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(cls.source)], check=True)
        subprocess.run(["git", "-C", str(cls.source), "update-ref", "refs/tags/v1.1.0", "HEAD"], check=True)

    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = self.directory / "order-hub"
        self.config = {
            "project": "order",
            "name": "订单管理",
            "description": "处理订单查询和状态更新。\n供运营团队使用。",
            "product_owner": "@product",
            "technical_owner": "技术负责人李四",
            "origin": "git@example.com:team/order-hub.git",
            "repositories": [
                {"url": "git@example.com:team/order-web.git", "default_branch": "develop", "role": "frontend"},
                {"url": "https://example.com/team/order-api.git", "default_branch": "main", "role": "backend"},
            ],
        }
        self.env = dict(os.environ, GIT_AUTHOR_NAME="测试用户", GIT_AUTHOR_EMAIL="test@example.com",
                        GIT_COMMITTER_NAME="测试用户", GIT_COMMITTER_EMAIL="test@example.com",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="0")

    def initialize(self, *, check=True, source=None, version="1.1.0"):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/vibe_init_workspace.py"), str(self.target),
             "--source", str(source or self.source), "--version", version],
            input=json.dumps(self.config), text=True, capture_output=True, env=self.env,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.target), *args], text=True).strip()

    def test_creates_project_from_pinned_framework_and_commits(self):
        self.target.mkdir()
        result = json.loads(self.initialize().stdout)

        self.assertEqual(result["status"], "created")
        self.assertEqual(result["version"], "1.1.0")
        self.assertEqual(result["commit"], self.git("rev-parse", "HEAD"))
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("remote", "get-url", "origin"), self.config["origin"])
        self.assertEqual(result["path"], str(self.target.resolve()))
        self.assertTrue((self.target / "docs/requirements/.gitkeep").is_file())
        self.assertFalse((self.target / "examples").exists())
        self.assertIn('approver_G1: "@product"', self.git("show", "HEAD:config/project.yaml"))
        self.assertIn('owner_agent: "frontend-dev"', self.git("show", "HEAD:config/repositories.yaml"))
        self.assertIn('default_branch: "develop"', self.git("show", "HEAD:config/repositories.yaml"))
        self.assertIn('owner_agent: "backend-dev"', self.git("show", "HEAD:config/repositories.yaml"))
        self.assertIn(self.config["description"], self.git("show", "HEAD:docs/project/overview.md"))
        self.assertIn("| 技术负责人 | 技术负责人李四 | TRD |", self.git("show", "HEAD:docs/project/overview.md"))
        readme = self.git("show", "HEAD:README.md")
        self.assertIn("# 订单管理 · 研发控制面", readme)
        self.assertIn(self.config["description"], readme)

    def test_current_directory_keeps_directory_identity(self):
        self.target.mkdir()
        inode = self.target.stat().st_ino
        self.initialize()
        self.assertEqual(self.target.stat().st_ino, inode)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_empty_repositories_and_repeat_keep_existing_edits(self):
        self.config.pop("repositories")
        self.config.pop("origin")
        initial = json.loads(self.initialize().stdout)
        readme = self.target / "README.md"
        readme.write_text("项目自己的 README\n", encoding="utf-8")

        repeated = json.loads(self.initialize(source="https://example.invalid/missing.git").stdout)

        self.assertEqual(repeated["status"], "exists")
        self.assertEqual(repeated["commit"], initial["commit"])
        self.assertEqual(readme.read_text(encoding="utf-8"), "项目自己的 README\n")
        self.assertEqual(self.git("remote"), "")
        config = self.git("show", "HEAD:config/repositories.yaml")
        self.assertEqual([line for line in config.splitlines() if line and not line.startswith("#")],
                         ["repositories: {}"])

    def test_other_directory_and_incomplete_workspace_are_preserved(self):
        self.target.mkdir()
        existing = self.target / "notes.txt"
        existing.write_text("已有内容", encoding="utf-8")
        result = self.initialize(check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("已有内容", result.stderr)
        self.assertEqual(existing.read_text(encoding="utf-8"), "已有内容")

        lock = self.target / ".vibe/framework.lock"
        lock.parent.mkdir()
        lock.write_text("version: 1.1.0\n", encoding="utf-8")
        result = self.initialize(check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("初始化未完成", result.stderr)

    def test_wrong_project_or_different_origin_cannot_reuse_directory(self):
        self.initialize()
        self.config["origin"] = "git@example.com:other/order-hub.git"
        self.assertIn("origin", self.initialize(check=False).stderr)
        self.config["project"] = "billing"
        self.assertIn("billing", self.initialize(check=False).stderr)
        self.assertEqual(self.git("remote", "get-url", "origin"), "git@example.com:team/order-hub.git")

    def test_failed_framework_lookup_leaves_target_empty(self):
        self.target.mkdir()
        result = self.initialize(check=False, version="9.9.9")
        self.assertEqual(result.returncode, 1)
        self.assertIn("9.9.9", result.stderr)
        self.assertEqual(list(self.target.iterdir()), [])
        self.assertEqual(list(self.directory.iterdir()), [self.target])

    def test_failed_signing_falls_back_without_changing_signing_configuration(self):
        self.env.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="true",
                        GIT_CONFIG_KEY_1="gpg.program", GIT_CONFIG_VALUE_1="false")
        result = self.initialize()
        self.assertIn("签名失败", result.stderr)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        self.assertEqual(self.git("log", "-1", "--format=%G?"), "N")
        self.assertNotIn("gpgsign", (self.target / ".git/config").read_text())

    def test_interrupted_copy_is_not_reported_as_existing_workspace(self):
        self.initialize()
        (self.target / ".vibe-initializing").write_text("上次初始化中断")
        (self.target / "README.md").unlink()
        result = self.initialize(check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("初始化未完成", result.stderr)
        self.assertTrue((self.target / ".vibe-initializing").exists())

    def test_invalid_details_fail_before_creating_target(self):
        self.config["repositories"][0]["default_branch"] = "bad branch"
        result = self.initialize(check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("默认分支", result.stderr)
        self.assertFalse(self.target.exists())

    def test_symlink_is_not_a_target(self):
        real = self.directory / "real"
        real.mkdir()
        self.target.symlink_to(real, target_is_directory=True)
        result = self.initialize(check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("符号链接", result.stderr)
        self.assertEqual(list(real.iterdir()), [])
