"""vibe_framework.py 单元测试：python3 -m unittest discover tests -v"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("vibe_framework", ROOT / "scripts" / "vibe_framework.py")
vf = importlib.util.module_from_spec(spec)
sys.modules["vibe_framework"] = vf
spec.loader.exec_module(vf)


class ManifestTest(unittest.TestCase):
    def test_parse(self):
        m = vf.parse_manifest("version: 1.1.0\nowned:\n  - standards/**   # 注释\n  - .ignore\n"
                              "managed_blocks:\n  - AGENTS.md\nseed:\n  - config/project.yaml\n"
                              "  README.md: templates/project-README.md\n")
        self.assertEqual(m.version, "1.1.0")
        self.assertEqual(m.owned, ["standards/**", ".ignore"])
        self.assertEqual(m.managed_blocks, ["AGENTS.md"])
        self.assertEqual(m.seed, {"config/project.yaml": "config/project.yaml",
                                  "README.md": "templates/project-README.md"})

    def test_unknown_line_raises(self):
        with self.assertRaises(vf.FrameworkError):
            vf.parse_manifest("version: 1\n乱写一行\n")

    def test_missing_version_raises(self):
        with self.assertRaises(vf.FrameworkError):
            vf.parse_manifest("owned:\n  - a\n")

    def test_match(self):
        self.assertTrue(vf.match("standards/**", "standards/a/b.md"))
        self.assertTrue(vf.match(".claude/skills/**", ".claude/skills/x/SKILL.md"))
        self.assertFalse(vf.match("standards/*", "standards/a/b.md"))
        self.assertFalse(vf.match("standards/**", "standards-x/a.md"))

    def test_classify(self):
        m = vf.Manifest("1", ["standards/**"], ["AGENTS.md"], {"README.md": "templates/project-README.md"})
        self.assertEqual([vf.classify(m, p) for p in ("standards/x.md", "AGENTS.md", "README.md", "docs/prd/a.md",
                                                      "standards/local/x.md")],
                         ["owned", "managed", "seed", "project", "project"])


class BlockTest(unittest.TestCase):
    TEXT = "# 头\n<!-- vibe:begin 说明 -->\n框架\n<!-- vibe:end -->\n## 项目补充规则\n本地\n"

    def test_split_and_replace(self):
        head, inner, tail = vf.split_block(self.TEXT)
        self.assertEqual(inner, "框架\n")
        self.assertTrue(tail.startswith("<!-- vibe:end -->"))
        self.assertEqual(vf.replace_block(self.TEXT, "新\n"),
                         self.TEXT.replace("框架\n", "新\n"))

    def test_hash_comment_markers(self):
        self.assertEqual(vf.split_block("a\n# vibe:begin x\n/repos/*\n# vibe:end\nb\n")[1], "/repos/*\n")

    def test_prose_mentioning_marker_is_not_marker(self):
        text = "<!-- vibe:begin -->\n说明：`vibe:end` 标记\n其他\n<!-- vibe:end -->\n尾\n"
        head, inner, tail = vf.split_block(text)
        self.assertEqual(inner, "说明：`vibe:end` 标记\n其他\n")
        self.assertTrue(tail.startswith("<!-- vibe:end -->"))

    def test_missing_or_unpaired(self):
        self.assertIsNone(vf.split_block("无标记\n"))
        self.assertIsNone(vf.split_block("<!-- vibe:begin -->\n只有开始\n"))


GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}

MANIFEST = "version: 1.1.0\nowned:\n  - standards/**\nmanaged_blocks:\n  - AGENTS.md\n"
CHANGELOG = """# 变更日志

## [1.2.0] - 2026-11-30
### 新增
- 新增 C
### 需人工迁移
- 迁移 X

## [1.1.0] - 2026-11-23
### 变更
- 变更 B
- 变更 B2

## [1.0.0] - 2026-11-01
### 新增
- 初始
"""


def _run_git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


@unittest.skipUnless(shutil.which("git"), "需要 git")
class SourceBase(unittest.TestCase):
    """可复用夹具：self.src 为框架源仓库，self.proj 为项目目录；release() 提交并打 tag。"""

    def setUp(self):
        self._env = {k: os.environ.get(k) for k in GIT_ENV}
        os.environ.update(GIT_ENV)
        self._tmp = tempfile.mkdtemp()
        self.src = Path(self._tmp) / "src"
        self.proj = Path(self._tmp) / "proj"
        self.src.mkdir()
        self.proj.mkdir()
        _run_git(self.src, "init", "--quiet")

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def release(self, version, files):
        """files: 路径 -> 内容（str/bytes），None 表示删除。提交并打 v{version} tag。"""
        for rel, content in files.items():
            f = self.src / rel
            if content is None:
                f.unlink()
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        _run_git(self.src, "add", "-A")
        _run_git(self.src, "commit", "--quiet", "--allow-empty", "-m", f"release {version}")
        _run_git(self.src, "tag", f"v{version}")


class SourceTest(SourceBase):
    def test_versions_files_read(self):
        self.release("1.0.0", {"standards/a.md": "A1\n"})
        self.release("1.1.0", {"framework.yaml": MANIFEST, "standards/a.md": "A2\n", "CHANGELOG.md": CHANGELOG})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        self.assertEqual(s.versions(), ["1.0.0", "1.1.0"])
        self.assertEqual(s.read("1.0.0", "standards/a.md"), b"A1\n")
        self.assertIsNone(s.read("1.0.0", "framework.yaml"))
        self.assertEqual(s.manifest("1.0.0").owned, s.manifest("1.1.0").owned)
        self.assertIn("standards/a.md", s.files("1.1.0"))
        self.assertEqual(len(s.commit("1.1.0")), 40)
        self.assertTrue((self.proj / ".vibe/cache/framework.git").is_dir())

    def test_chinese_path(self):
        self.release("1.0.0", {"framework.yaml": MANIFEST, "standards/00-流程总纲.md": "总纲\n"})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        self.assertIn("standards/00-流程总纲.md", s.files("1.0.0"))
        self.assertEqual(s.read("1.0.0", "standards/00-流程总纲.md"), "总纲\n".encode("utf-8"))

    def test_fetch_twice_picks_up_new_tag(self):
        self.release("1.0.0", {"framework.yaml": MANIFEST})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        self.release("1.0.1", {"x": "1"})
        s.fetch()
        self.assertEqual(s.versions(), ["1.0.0", "1.0.1"])

    def test_semver_sort(self):
        for v in ("1.9.0", "1.10.0", "1.2.0"):
            self.release(v, {"framework.yaml": MANIFEST, "f": v})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        self.assertEqual(s.versions(), ["1.2.0", "1.9.0", "1.10.0"])
        self.assertEqual(vf.semver("1.10.0"), (1, 10, 0))

    def test_changelog_range(self):
        self.release("1.0.0", {"framework.yaml": MANIFEST})
        self.release("1.1.0", {"x": "1"})
        self.release("1.2.0", {"CHANGELOG.md": CHANGELOG})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        got = s.changelog("1.0.0", "1.2.0")
        self.assertEqual({v for v, _, _ in got}, {"1.1.0", "1.2.0"})
        self.assertIn(("1.2.0", "需人工迁移", ["迁移 X"]), got)
        self.assertIn(("1.1.0", "变更", ["变更 B", "变更 B2"]), got)

    def test_unknown_version_raises(self):
        self.release("1.0.0", {"framework.yaml": MANIFEST})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        with self.assertRaises(vf.FrameworkError):
            s.commit("9.9.9")

    def test_no_manifest_anywhere_raises(self):
        self.release("1.0.0", {"a": "1"})
        s = vf.Source(self.proj, str(self.src))
        s.fetch()
        with self.assertRaises(vf.FrameworkError):
            s.manifest("1.0.0")

    def test_fetch_bad_url_raises(self):
        s = vf.Source(self.proj, "/不存在")
        with self.assertRaises(vf.FrameworkError):
            s.fetch()
        self.assertFalse((self.proj / ".vibe/cache/framework.git").exists())


SRC_FILES = {
    "framework.yaml": MANIFEST + "seed:\n  - config/project.yaml\n  README.md: templates/project-README.md\n",
    "standards/a.md": "A\n",
    "standards/00-流程总纲.md": "总纲\n",
    "AGENTS.md": "头\n<!-- vibe:begin -->\n框架规则\n<!-- vibe:end -->\n## 项目补充规则\n",
    "config/project.yaml": "name: demo\n",
    "templates/project-README.md": "# 项目介绍\n",
    "examples/demo.md": "示例\n",
    "CHANGELOG.md": CHANGELOG,
}


class LockInitStatusTest(SourceBase):
    def setUp(self):
        super().setUp()
        self.release("1.0.0", SRC_FILES)
        self.release("1.1.0", {"standards/a.md": "A2\n"})
        self.release("1.2.0", {"standards/a.md": "A3\n"})

    def init_project(self, version="1.1.0"):
        """可复用夹具：init 到 self.proj，并把项目初始化为已提交的干净 git 仓库。"""
        vf.init(self.proj, str(self.src), version)
        (self.proj / ".gitignore").write_text(".vibe/cache/\n", encoding="utf-8")
        _run_git(self.proj, "init", "--quiet")
        _run_git(self.proj, "add", "-A")
        _run_git(self.proj, "commit", "--quiet", "-m", "init")

    def test_init_writes_layers(self):
        written = vf.init(self.proj, str(self.src), "1.1.0")
        self.assertEqual((self.proj / "standards/a.md").read_text(encoding="utf-8"), "A2\n")
        self.assertTrue((self.proj / "standards/00-流程总纲.md").exists())
        self.assertIn("框架规则", (self.proj / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertTrue((self.proj / "config/project.yaml").exists())
        self.assertEqual((self.proj / "README.md").read_text(encoding="utf-8"), "# 项目介绍\n")
        self.assertFalse((self.proj / "examples").exists())
        self.assertFalse((self.proj / "framework.yaml").exists())
        self.assertIn("standards/a.md", written)
        lock = vf.read_lock(self.proj)
        self.assertEqual(lock["version"], "1.1.0")
        self.assertEqual(lock["commit"], _run_git(self.src, "rev-parse", "v1.1.0^{commit}"))
        self.assertEqual(lock["source"], str(self.src))

    def test_init_default_latest(self):
        vf.init(self.proj, str(self.src), None)
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.2.0")

    def test_init_refuses_when_locked(self):
        vf.init(self.proj, str(self.src), "1.1.0")
        with self.assertRaises(vf.FrameworkError):
            vf.init(self.proj, str(self.src), "1.1.0")

    def test_init_keeps_existing_seed(self):
        (self.proj / "config").mkdir()
        (self.proj / "config/project.yaml").write_text("name: mine\n", encoding="utf-8")
        vf.init(self.proj, str(self.src), "1.1.0")
        self.assertEqual((self.proj / "config/project.yaml").read_text(encoding="utf-8"), "name: mine\n")

    def test_read_lock_missing(self):
        with self.assertRaises(vf.FrameworkError):
            vf.read_lock(self.proj)

    def test_adopt_lists_local_changes(self):
        # 手工复制 1.1.0 的文件
        for rel in ("standards/a.md", "standards/00-流程总纲.md", "AGENTS.md"):
            f = self.proj / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(_show(self.src, "v1.1.0", rel))
        (self.proj / "standards/a.md").write_text("本地改过\n", encoding="utf-8")
        agents = self.proj / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8").replace("框架规则", "被改的规则"), encoding="utf-8")
        changed = vf.adopt(self.proj, str(self.src), "1.1.0")
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.1.0")
        self.assertIn("standards/a.md", changed)
        self.assertIn("AGENTS.md", changed)
        self.assertNotIn("standards/00-流程总纲.md", changed)

    def test_adopt_ignores_outside_block_edit(self):
        for rel in ("standards/a.md", "standards/00-流程总纲.md", "AGENTS.md"):
            f = self.proj / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(_show(self.src, "v1.1.0", rel))
        agents = self.proj / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "项目自己的\n", encoding="utf-8")
        self.assertEqual(vf.adopt(self.proj, str(self.src), "1.1.0"), [])

    def test_local_changes_missing_owned(self):
        self.init_project("1.1.0")
        (self.proj / "standards/a.md").unlink()
        owned, managed = vf.local_changes(self.proj, vf.Source(self.proj, str(self.src)), "1.1.0")
        self.assertEqual(owned, ["standards/a.md"])
        self.assertEqual(managed, [])

    def test_status_output(self):
        self.init_project("1.1.0")
        (self.proj / "standards/a.md").write_text("改\n", encoding="utf-8")
        out = vf.status(self.proj)
        self.assertIn("框架版本：1.1.0", out)
        self.assertIn("可升级到：1.2.0", out)
        self.assertIn("  - standards/a.md", out)
        self.assertIn("受管区块被改过：无", out)

    def test_status_offline(self):
        self.init_project("1.1.0")
        lock = self.proj / ".vibe/framework.lock"
        lock.write_text(lock.read_text(encoding="utf-8").replace(str(self.src), "/不存在的源"), encoding="utf-8")
        shutil.rmtree(self.proj / ".vibe/cache")
        out = vf.status(self.proj)
        self.assertIn("框架版本：1.1.0", out)
        self.assertIn("无法连接框架源", out)


def _show(repo, ref, path):
    return subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], check=True, capture_output=True).stdout


if __name__ == "__main__":
    unittest.main()
