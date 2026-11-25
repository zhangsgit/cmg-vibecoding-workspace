"""用真实本地发布源验证安装包、缓存复用与目录保护，无外网依赖。"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import vibe_init_workspace as workspace
import package_init_workspace_skill as packaging


@unittest.skipUnless((ROOT / ".claude/skills/init-workspace/SKILL.md").is_file(), "仅在框架源验证用户级打包")
class UserWorkspaceSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.source = cls.root / "source"
        shutil.copytree(ROOT, cls.source, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        cls.env = dict(os.environ, GIT_AUTHOR_NAME="测试", GIT_AUTHOR_EMAIL="test@example.com",
                       GIT_COMMITTER_NAME="测试", GIT_COMMITTER_EMAIL="test@example.com",
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="0")
        for args in (("init", "--quiet"), ("add", "."), ("commit", "--quiet", "-m", "测试版本"),
                     ("tag", "v1.3.0")):
            subprocess.run(["git", "-C", str(cls.source), *args], env=cls.env, check=True)
        archive = cls.root / "skill.zip"
        packaging.package(ROOT, archive, str(cls.source), "1.3.0")
        with ZipFile(archive) as bundle:
            bundle.extractall(cls.root / "installed")
        cls.bootstrap = cls.root / "installed/init-workspace/scripts/bootstrap.py"

    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = self.directory / "project"
        self.target.mkdir()
        self.cache = self.directory / "cache"
        self.data = {"project": "demo", "name": "测试项目", "description": "验证初始化",
                     "product_owner": "产品", "technical_owner": "技术"}

    def call(self, *args):
        return subprocess.run([sys.executable, "-B", str(self.bootstrap), "--cache-dir", str(self.cache), *args],
                              cwd=self.target, env=self.env, input=json.dumps(self.data),
                              text=True, capture_output=True)

    def test_packaged_skill_initializes_current_directory_and_reuses_cache_offline(self):
        inode = self.target.stat().st_ino
        result = self.call()
        self.assertEqual(result.returncode, 0, result.stderr)
        created = json.loads(result.stdout)
        self.assertEqual(created["status"], "created")
        self.assertEqual(self.target.stat().st_ino, inode)
        lock = (self.target / ".vibe/framework.lock").read_text()
        self.assertIn(self.source.resolve().as_uri(), lock)
        self.assertFalse((self.target / ".agents/skills/init-workspace").exists())
        self.assertTrue((self.target / ".agents/skills/write-prd/SKILL.md").is_file())
        self.assertEqual(subprocess.check_output(["git", "-C", str(self.target), "status", "--porcelain"],
                                                text=True, env=self.env), "")
        # 用当前独享的源副本验证网络源不可用后，相同缓存仍可创建另一个项目。
        local_source = self.directory / "source"
        shutil.copytree(self.source, local_source)
        first = self.call("--source", str(local_source), str(self.directory / "first"))
        self.assertEqual(first.returncode, 0, first.stderr)
        local_source.rename(self.directory / "source-unavailable")
        second = self.call("--source", local_source.resolve().as_uri(), str(self.directory / "second"))
        self.assertEqual(second.returncode, 0, second.stderr)
        readme = self.target / "README.md"
        readme.write_text("用户改动")
        repeated = self.call()
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertEqual(json.loads(repeated.stdout)["status"], "exists")
        self.assertEqual(readme.read_text(), "用户改动")

    def test_check_and_invalid_targets_do_not_download(self):
        result = self.call("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.cache.exists())
        (self.target / "notes").write_text("保留")
        result = self.call()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.cache.exists())
        self.assertEqual((self.target / "notes").read_text(), "保留")

    def test_rejects_unsafe_sources_and_unpinned_versions(self):
        for args in (("--source", "ext::sh bad"), ("--source", "https://token@example.com/repo.git"),
                     ("--version", "HEAD"), ("--version", "latest")):
            result = self.call(*args)
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.cache.exists())

    def test_missing_tag_preserves_target_and_does_not_publish_cache(self):
        result = self.call("--version", "9.9.9")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(self.target.iterdir()), [])
        self.assertEqual(list(self.cache.rglob("*.git")), [])
        self.assertEqual(list(self.cache.rglob("*.lock")), [])

    def test_copy_failure_rolls_back_and_keeps_open_directory(self):
        stage = self.directory / "stage"
        stage.mkdir()
        (stage / "a").write_text("a")
        (stage / "b").write_text("b")
        inode = self.target.stat().st_ino
        with patch.object(workspace.shutil, "copyfileobj", side_effect=OSError("磁盘空间不足")):
            with self.assertRaises(OSError):
                workspace.install_stage(stage, self.target)
        self.assertEqual(self.target.stat().st_ino, inode)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_python_resources_sync_and_package_do_not_need_source_tree(self):
        self.assertTrue(self.bootstrap.is_file())
        subprocess.run([sys.executable, str(self.bootstrap), "--help"], check=True, capture_output=True)
        import codex_sync
        built = codex_sync.build(ROOT)
        self.assertIn(ROOT / ".agents/skills/init-workspace/scripts/bootstrap.py", built)


if __name__ == "__main__":
    unittest.main()
