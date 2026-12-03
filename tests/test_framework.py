"""vibe_framework.py 单元测试：python3 -m unittest discover tests -v"""
import importlib.util
import os
import re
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

    def test_acceptance_assets_are_project_owned_even_with_greedy_manifest(self):
        manifest = vf.Manifest("1.8.0", ["acceptance/**", "**"], [], {})
        for path in ("acceptance/TASK-001/test_permission.py", "acceptance/TASK-001/fixtures.py",
                     "acceptance/support/http_client.py", "acceptance/reports/task-001.txt"):
            with self.subTest(path=path):
                self.assertEqual(vf.classify(manifest, path), "project")

    def test_classify_project_layer_hardcoded(self):
        greedy = ["docs/**", "tasks/**", "config/**", "repos.lock", "repos/**", ".vibe/**", "standards/**"]
        m = vf.Manifest("1", greedy, [], {"docs/project/overview.md": "templates/overview.md"})
        for p in ("docs/prd/a.md", "tasks/TASK-001.md", "config/project.yaml", "repos.lock", "repos/x/a.py",
                  ".vibe/framework.lock", "standards/local/x.md"):
            with self.subTest(path=p):
                self.assertEqual(vf.classify(m, p), "project")
        self.assertEqual(vf.classify(m, "repos/README.md"), "owned")
        self.assertEqual(vf.classify(m, "docs/project/overview.md"), "seed")
        self.assertEqual(vf.classify(m, "standards/a.md"), "owned")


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


def isolate_git(case: unittest.TestCase) -> None:
    """测试期间隔离 git 配置：作者信息固定，忽略本机 system / global 配置（如 commit.gpgsign、core.hooksPath）。"""
    fd, empty = tempfile.mkstemp(prefix="gitconfig-")
    os.close(fd)
    env = dict(GIT_ENV, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=empty)
    saved = {k: os.environ.get(k) for k in env}

    def restore():
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        os.unlink(empty)

    os.environ.update(env)
    case.addCleanup(restore)


def _run_git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


@unittest.skipUnless(shutil.which("git"), "需要 git")
class SourceBase(unittest.TestCase):
    """可复用夹具：self.src 为框架源仓库，self.proj 为项目目录；release() 提交并打 tag。"""

    def setUp(self):
        isolate_git(self)
        self._tmp = tempfile.mkdtemp()
        self.src = Path(self._tmp) / "src"
        self.proj = Path(self._tmp) / "proj"
        self.src.mkdir()
        self.proj.mkdir()
        _run_git(self.src, "init", "--quiet")

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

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

    def init_project(self, version="1.1.0"):
        """可复用夹具：init 到 self.proj，并把项目初始化为已提交的干净 git 仓库。"""
        vf.init(self.proj, str(self.src), version)
        (self.proj / ".gitignore").write_text(".vibe/cache/\n", encoding="utf-8")
        _run_git(self.proj, "init", "--quiet")
        self.commit_project("init")

    def commit_project(self, msg="改动"):
        _run_git(self.proj, "add", "-A")
        _run_git(self.proj, "commit", "--quiet", "--allow-empty", "-m", msg)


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

    def test_fetch_uses_current_url(self):
        self.release("1.0.0", {"framework.yaml": MANIFEST})
        vf.Source(self.proj, str(self.src)).fetch()
        other = Path(self._tmp) / "other"
        other.mkdir()
        _run_git(other, "init", "--quiet")
        (other / "framework.yaml").write_text(MANIFEST, encoding="utf-8")
        _run_git(other, "add", "-A")
        _run_git(other, "commit", "--quiet", "-m", "b")
        _run_git(other, "tag", "v2.0.0")
        s = vf.Source(self.proj, str(other))
        s.fetch()
        self.assertIn("2.0.0", s.versions())

    def test_cache_ignores_itself(self):
        self.release("1.0.0", {"framework.yaml": MANIFEST})
        _run_git(self.proj, "init", "--quiet")
        vf.adopt(self.proj, str(self.src), "1.0.0")
        self.assertFalse((self.proj / ".gitignore").exists())
        out = _run_git(self.proj, "status", "--porcelain", "--untracked-files=all")
        self.assertEqual(out, "?? .vibe/framework.lock")

    def test_fixture_ignores_hostile_global_git_config(self):
        hostile = Path(self._tmp) / "hostile-config"
        hostile.write_text("[commit]\n\tgpgsign = true\n[tag]\n\tgpgSign = true\n"
                           "[core]\n\thooksPath = /nonexistent-hooks\n", encoding="utf-8")
        saved = os.environ.get("GIT_CONFIG_GLOBAL")
        os.environ["GIT_CONFIG_GLOBAL"] = str(hostile)
        try:
            inner = unittest.TestCase()
            isolate_git(inner)
            self.assertNotEqual(os.environ["GIT_CONFIG_GLOBAL"], str(hostile))
            self.release("1.0.0", {"framework.yaml": MANIFEST})  # commit + tag 不受 gpgsign 影响
            inner.doCleanups()
            self.assertEqual(os.environ["GIT_CONFIG_GLOBAL"], str(hostile))
        finally:
            if saved is None:
                os.environ.pop("GIT_CONFIG_GLOBAL", None)
            else:
                os.environ["GIT_CONFIG_GLOBAL"] = saved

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

    def test_read_lock_missing_field(self):
        lock = self.proj / ".vibe/framework.lock"
        lock.parent.mkdir(parents=True)
        lock.write_text("version: 1.1.0\n", encoding="utf-8")
        with self.assertRaisesRegex(vf.FrameworkError, "锁定文件缺少字段"):
            vf.read_lock(self.proj)


PNG = b"\x89PNG\r\n\x1a\n\x00\xffbase"


class UpgradeTest(SourceBase):
    """项目先 init 到 1.1.0，各用例再由源发布 1.2.0。"""

    def setUp(self):
        super().setUp()
        files = dict(SRC_FILES)
        files["CHANGELOG.md"] = "# 变更日志\n"
        files["standards/m.md"] = "1\n2\n3\n4\n5\n6\n"
        files["standards/old.md"] = "旧\n"
        files["standards/old2.md"] = "旧2\n"
        files["standards/img.png"] = PNG
        self.release("1.1.0", files)
        self.init_project("1.1.0")

    def read(self, rel):
        return (self.proj / rel).read_text(encoding="utf-8")

    def write(self, rel, text):
        (self.proj / rel).write_text(text, encoding="utf-8")

    def upgrade(self, **kw):
        kw.setdefault("verify", False)
        return vf.upgrade(self.proj, **kw)

    def snapshot(self):
        out = {}
        for p in self.proj.rglob("*"):
            rel = p.relative_to(self.proj).as_posix()
            if p.is_file() and not rel.startswith((".git/", ".vibe/cache/")):
                out[rel] = p.read_bytes()
        return out

    def actions(self, version="1.2.0"):
        src = vf.Source(self.proj, str(self.src))
        src.fetch()
        return {c.path: c.action for c in vf.plan_upgrade(self.proj, src, "1.1.0", version)}

    def test_unchanged_file_replaced(self):
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        acts = self.actions()
        self.assertEqual(acts["standards/a.md"], "替换")
        self.assertNotIn("standards/m.md", acts)  # 上游 = 基线不记入
        self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "A3\n")

    def test_local_change_kept_when_upstream_same(self):
        self.write("standards/a.md", "本地\n")
        self.commit_project()
        self.release("1.2.0", {"standards/m.md": "x\n"})
        self.assertEqual(self.actions()["standards/a.md"], "保留本地")
        report = self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "本地\n")
        self.assertIn("standards/a.md", report)

    def test_both_changed_merges_cleanly(self):
        self.write("standards/m.md", "1本地\n2\n3\n4\n5\n6\n")
        self.commit_project()
        self.release("1.2.0", {"standards/m.md": "1\n2\n3\n4\n5上游\n6\n"})
        self.assertEqual(self.actions()["standards/m.md"], "合并")
        self.upgrade()
        self.assertEqual(self.read("standards/m.md"), "1本地\n2\n3\n4\n5上游\n6\n")

    def test_both_changed_conflict(self):
        self.write("standards/a.md", "本地\n")
        self.commit_project()
        self.release("1.2.0", {"standards/a.md": "上游\n"})
        self.assertEqual(self.actions()["standards/a.md"], "冲突")
        report = self.upgrade()
        text = self.read("standards/a.md")
        self.assertIn("<<<<<<<", text)
        self.assertIn("本地", text)
        self.assertIn("上游", text)
        self.assertFalse((self.proj / "standards/a.md.orig").exists())
        self.assertIn("冲突", report)
        self.assertIn("standards/a.md", report)

    def test_added_and_deleted(self):
        self.write("standards/old2.md", "本地改过\n")
        self.commit_project()
        self.release("1.2.0", {"standards/new.md": "新\n", "standards/old.md": None, "standards/old2.md": None})
        acts = self.actions()
        self.assertEqual((acts["standards/new.md"], acts["standards/old.md"], acts["standards/old2.md"]),
                         ("新增", "删除", "保留并警告"))
        report = self.upgrade()
        self.assertEqual(self.read("standards/new.md"), "新\n")
        self.assertFalse((self.proj / "standards/old.md").exists())
        self.assertEqual(self.read("standards/old2.md"), "本地改过\n")
        self.assertIn("standards/old2.md", report)

    def test_added_file_existing_locally_merges(self):
        self.write("standards/new.md", "本地已有\n")
        self.commit_project()
        self.release("1.2.0", {"standards/new.md": "上游新\n"})
        self.assertEqual(self.actions()["standards/new.md"], "冲突")
        self.upgrade()
        self.assertIn("<<<<<<<", self.read("standards/new.md"))

    def test_managed_block_only_inner_replaced(self):
        self.write("AGENTS.md", self.read("AGENTS.md").replace("头\n", "本地头\n") + "项目自己的规则\n")
        self.commit_project()
        self.release("1.2.0", {"AGENTS.md": "上游头\n<!-- vibe:begin -->\n新框架规则\n<!-- vibe:end -->\n上游尾\n"})
        self.assertEqual(self.actions()["AGENTS.md"], "替换")
        self.upgrade()
        self.assertEqual(self.read("AGENTS.md"),
                         "本地头\n<!-- vibe:begin -->\n新框架规则\n<!-- vibe:end -->\n## 项目补充规则\n项目自己的规则\n")

    def test_managed_block_inner_merged(self):
        self.write("AGENTS.md", self.read("AGENTS.md").replace("框架规则\n", "框架规则\n本地加的\n"))
        self.commit_project()
        self.release("1.2.0", {"AGENTS.md": "头\n<!-- vibe:begin -->\n上游加的\n框架规则\n<!-- vibe:end -->\n"})
        self.assertEqual(self.actions()["AGENTS.md"], "合并")
        self.upgrade()
        self.assertEqual(self.read("AGENTS.md"),
                         "头\n<!-- vibe:begin -->\n上游加的\n框架规则\n本地加的\n<!-- vibe:end -->\n## 项目补充规则\n")

    def test_missing_markers_aborts_before_writing(self):
        self.write("AGENTS.md", "没有标记了\n")
        self.commit_project()
        self.release("1.2.0", {"standards/a.md": "A3\n",
                               "AGENTS.md": "头\n<!-- vibe:begin -->\n新\n<!-- vibe:end -->\n"})
        before = self.snapshot()
        with self.assertRaisesRegex(vf.FrameworkError, "AGENTS.md"):
            self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "A\n")
        self.assertEqual(self.snapshot(), before)

    def test_binary_file_conflict_keeps_local(self):
        (self.proj / "standards/img.png").write_bytes(PNG + b"local")
        self.commit_project()
        self.release("1.2.0", {"standards/img.png": PNG + b"up"})
        self.assertEqual(self.actions()["standards/img.png"], "冲突")
        self.upgrade()
        self.assertEqual((self.proj / "standards/img.png").read_bytes(), PNG + b"local")

    def test_seed_and_project_layer_untouched(self):
        (self.proj / "docs/prd").mkdir(parents=True)
        self.write("docs/prd/x.md", "需求\n")
        self.commit_project()
        before = (self.read("config/project.yaml"), self.read("README.md"))
        self.release("1.2.0", {"config/project.yaml": "name: 新\n", "templates/project-README.md": "# 新\n",
                               "docs/prd/x.md": "上游\n"})
        self.upgrade()
        self.assertEqual((self.read("config/project.yaml"), self.read("README.md")), before)
        self.assertEqual(self.read("docs/prd/x.md"), "需求\n")

    def test_dirty_tree_refused(self):
        self.write("standards/a.md", "未提交\n")
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        with self.assertRaisesRegex(vf.FrameworkError, "未提交"):
            self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "未提交\n")
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.1.0")

    def test_cache_not_counted_as_dirty(self):
        self.write(".gitignore", "")
        self.commit_project("不忽略缓存")
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "A3\n")

    def test_dry_run_writes_nothing(self):
        self.write("standards/m.md", "1本地\n2\n3\n4\n5\n6\n")
        self.commit_project()
        self.release("1.2.0", {"standards/a.md": "A3\n", "standards/m.md": "1\n2\n3\n4\n5上游\n6\n",
                               "standards/old.md": None, "standards/new.md": "新\n"})
        before = self.snapshot()
        report = self.upgrade(dry_run=True)
        self.assertTrue(report.strip())
        self.assertIn("standards/a.md", report)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.1.0")

    def test_already_latest(self):
        report = self.upgrade()
        self.assertIn("已是最新", report)
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.1.0")

    def test_owned_path_reclassified_as_seed_kept(self):
        self.write("standards/a.md", "本地\n")
        self.commit_project()
        manifest = SRC_FILES["framework.yaml"] + "  standards/a.md: templates/a.md\n"
        self.release("1.2.0", {"framework.yaml": manifest, "templates/a.md": "模板\n", "standards/a.md": None})
        self.assertNotIn("standards/a.md", self.actions())
        self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "本地\n")

    def test_owned_unchanged_reclassified_as_seed_not_deleted(self):
        manifest = SRC_FILES["framework.yaml"] + "  standards/a.md: templates/a.md\n"
        self.release("1.2.0", {"framework.yaml": manifest, "templates/a.md": "模板\n", "standards/a.md": None})
        self.upgrade()
        self.assertEqual(self.read("standards/a.md"), "A\n")

    def test_downgrade_refused(self):
        self.release("1.0.9", {"standards/a.md": "旧版\n"})
        report = self.upgrade(to="1.0.9")
        self.assertIn("不支持降级（当前 1.1.0，目标 1.0.9）", report)
        self.assertNotIn("已是最新", report)
        self.assertEqual(self.read("standards/a.md"), "A\n")
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.1.0")

    def test_same_version_is_latest(self):
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        report = self.upgrade(to="1.1.0")
        self.assertIn("已是最新", report)
        self.assertEqual(self.read("standards/a.md"), "A\n")

    def test_unknown_target_raises(self):
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        with self.assertRaises(vf.FrameworkError):
            self.upgrade(to="9.9.9")
        self.assertEqual(self.read("standards/a.md"), "A\n")

    def test_changelog_migration_section(self):
        log = ("# 变更日志\n\n## [1.3.0] - 2026-12-10\n### 需人工迁移\n- 迁移 1.3\n### 修复\n- 修复 Z\n\n"
               "## [1.2.0] - 2026-11-30\n### 新增\n- 新增 C\n### 需人工迁移\n- 迁移 1.2\n\n"
               "## [1.1.0] - 2026-11-23\n### 需人工迁移\n- 旧迁移\n")
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        self.release("1.3.0", {"CHANGELOG.md": log})
        report = self.upgrade(to="1.3.0")
        _, _, rest = report.partition("需人工迁移")
        migration, _, other = rest.partition("其他变更说明")
        for s in ("1.2.0", "迁移 1.2", "1.3.0", "迁移 1.3"):
            self.assertIn(s, migration)
        self.assertNotIn("旧迁移", report)
        self.assertIn("新增 C", other)
        self.assertIn("修复 Z", other)
        self.assertIn("1.1.0 → 1.3.0", report)
        self.assertIn("chore/vibe-upgrade-1.3.0", report)

    def test_upgrade_unreachable_source_writes_nothing(self):
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        lock = self.proj / ".vibe/framework.lock"
        lock.write_text(lock.read_text(encoding="utf-8").replace(str(self.src), "/不存在的源"), encoding="utf-8")
        self.commit_project()
        shutil.rmtree(self.proj / ".vibe/cache")
        before = lock.read_bytes()
        with self.assertRaises(vf.FrameworkError):
            self.upgrade()
        self.assertEqual(lock.read_bytes(), before)
        self.assertEqual(self.read("standards/a.md"), "A\n")

    def test_lock_updated(self):
        self.release("1.2.0", {"standards/a.md": "A3\n"})
        self.upgrade()
        lock = vf.read_lock(self.proj)
        self.assertEqual(lock["version"], "1.2.0")
        self.assertEqual(lock["commit"], _run_git(self.src, "rev-parse", "v1.2.0^{commit}"))


class UpgradeWithoutManifestTest(SourceBase):
    """test_upgrade_from_version_without_manifest：源 1.0.0 无清单、AGENTS.md 无标记；1.1.0 引入清单与标记。"""

    AGENTS_V1 = "规则一\n规则二\n规则三\n"
    AGENTS_V2 = "<!-- vibe:begin -->\n规则一\n规则二\n规则三\n<!-- vibe:end -->\n## 项目补充规则\n"

    def setUp(self):
        super().setUp()
        self.release("1.0.0", {"standards/a.md": "A\n", "AGENTS.md": self.AGENTS_V1})
        self.release("1.1.0", {"framework.yaml": MANIFEST, "AGENTS.md": self.AGENTS_V2})
        for rel in ("standards/a.md", "AGENTS.md"):
            f = self.proj / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(_show(self.src, "v1.0.0", rel))

    def adopt_and_commit(self):
        vf.adopt(self.proj, str(self.src), "1.0.0")
        (self.proj / ".gitignore").write_text(".vibe/cache/\n", encoding="utf-8")
        _run_git(self.proj, "init", "--quiet")
        self.commit_project("adopt")

    def test_upgrade_from_version_without_manifest(self):
        self.adopt_and_commit()
        vf.upgrade(self.proj, verify=False)
        self.assertEqual((self.proj / "AGENTS.md").read_text(encoding="utf-8"), self.AGENTS_V2)
        self.assertEqual(vf.read_lock(self.proj)["version"], "1.1.0")

    def test_upgrade_from_version_without_manifest_changed_merges_whole_file(self):
        (self.proj / "AGENTS.md").write_text(self.AGENTS_V1 + "本地规则\n", encoding="utf-8")
        self.adopt_and_commit()
        vf.upgrade(self.proj, verify=False)
        text = (self.proj / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("本地规则", text)
        self.assertIn("<!-- vibe:begin -->", text)


class BaseWithoutManifestUsesTargetTest(SourceBase):
    """基线版本无清单时，以目标版本（而非最新版本）的清单作为基线清单。"""

    M11 = "version: 1.1.0\nowned:\n  - standards/**\n"
    M12 = ("version: 1.2.0\nowned:\n  - standards/**\n  - adapters/**\nseed:\n"
           "  standards/b.md: templates/b.md\n")

    def setUp(self):
        super().setUp()
        self.release("1.0.0", {"standards/a.md": "A\n", "standards/b.md": "B\n", "adapters/x.md": "X\n"})
        self.release("1.1.0", {"framework.yaml": self.M11, "standards/b.md": "B2\n", "adapters/x.md": None})
        self.release("1.2.0", {"framework.yaml": self.M12, "templates/b.md": "模板\n"})
        for rel in ("standards/a.md", "standards/b.md", "adapters/x.md"):
            f = self.proj / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(_show(self.src, "v1.0.0", rel))
        vf.adopt(self.proj, str(self.src), "1.0.0")
        _run_git(self.proj, "init", "--quiet")
        self.commit_project("adopt")

    def test_pattern_only_in_newest_untouched(self):
        vf.upgrade(self.proj, to="1.1.0", verify=False)
        self.assertEqual((self.proj / "adapters/x.md").read_text(encoding="utf-8"), "X\n")

    def test_base_classified_by_target_manifest(self):
        src = vf.Source(self.proj, str(self.src))
        acts = {c.path: c.action for c in vf.plan_upgrade(self.proj, src, "1.0.0", "1.1.0")}
        self.assertEqual(acts.get("standards/b.md"), "替换")  # 用最新清单会把 b.md 当 seed，基线为空而冲突
        vf.upgrade(self.proj, to="1.1.0", verify=False)
        self.assertEqual((self.proj / "standards/b.md").read_text(encoding="utf-8"), "B2\n")


@unittest.skipUnless((ROOT / "framework.yaml").is_file(), "仅在框架源仓库中运行（项目中没有 framework.yaml）")
class RepoManifestTest(unittest.TestCase):
    """校验本仓库作为框架源的清单与受管区块。"""

    @classmethod
    def setUpClass(cls):
        cls.manifest = vf.parse_manifest((ROOT / "framework.yaml").read_text(encoding="utf-8"))
        out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], check=True, capture_output=True).stdout
        cls.files = [p for p in out.decode("utf-8").split("\0") if p]

    def test_patterns_match_tracked_files(self):
        m = self.manifest
        for pattern in m.owned + m.managed_blocks:
            with self.subTest(pattern=pattern):
                self.assertTrue(any(vf.match(pattern, f) for f in self.files), f"{pattern} 未匹配到任何已跟踪文件")
        for target, source in m.seed.items():
            with self.subTest(seed=target):
                self.assertTrue(source in self.files, f"seed 来源 {source} 不是已跟踪文件")

    def test_source_only_files_not_distributed(self):
        prefixes = ("examples/", "docs/superpowers/", "media/", "tasks/")
        picked = [f for f in self.files if f.startswith(prefixes) or ("/" not in f and f.startswith("ZB "))]
        for prefix in prefixes:
            self.assertTrue(any(f.startswith(prefix) for f in picked), f"{prefix} 下没有已跟踪文件，测试无意义")
        self.assertTrue(any(f.startswith("ZB ") for f in picked))
        for f in picked:
            with self.subTest(path=f):
                self.assertEqual(vf.classify(self.manifest, f), "project")

    def test_agents_local_standard_links_are_seeded(self):
        references = set(re.findall(r"\]\((standards/local/[^)#]+)\)",
                                   (ROOT / "AGENTS.md").read_text(encoding="utf-8")))
        self.assertTrue(references, "AGENTS.md 未引用 standards/local 文件")
        for path in references:
            with self.subTest(path=path):
                self.assertIn(path, self.manifest.seed)
                self.assertIn(path, self.files)

    def test_managed_files_have_block(self):
        for path in ("AGENTS.md", "CLAUDE.md", ".gitignore"):
            with self.subTest(path=path):
                self.assertIn(path, self.manifest.managed_blocks)
                self.assertIsNotNone(vf.split_block((ROOT / path).read_text(encoding="utf-8")))


def _show(repo, ref, path):
    return subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], check=True, capture_output=True).stdout


if __name__ == "__main__":
    unittest.main()
