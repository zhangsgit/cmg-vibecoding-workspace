"""codex_sync.py（Claude → Codex 执行层生成）单元测试。"""
import importlib.util
import json
import shutil
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("codex_sync", ROOT / "scripts" / "codex_sync.py")
cs = importlib.util.module_from_spec(spec)
sys.modules["codex_sync"] = cs
spec.loader.exec_module(cs)

SKILL = """---
name: demo-write
description: 起草示例文档。
argument-hint: <PRD-ID>
---

# /demo-write：示例

输入：$ARGUMENTS

1. 运行 `python3 scripts/vibe.py gate $ARGUMENTS`。
2. 使用 Agent 工具调用 `product` 子 Agent，完成后提示使用 `/demo-write` 或 /demo-write。
3. 路径 docs/demo-write/x.md 与 `scripts/demo-write` 不应被改写。
"""

AGENT_RO = """---
name: reviewer
description: 只读评审 "Agent"。
tools: Read, Grep, Glob, Bash
model: inherit
---

# 角色：reviewer

建议下一步执行 /demo-write。
"""

AGENT_RW = AGENT_RO.replace("name: reviewer", "name: writer").replace("Read, Grep", "Read, Write, Edit, Grep")


class CodexSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / ".claude/skills/demo-write").mkdir(parents=True)
        (self.tmp / ".claude/agents").mkdir(parents=True)
        (self.tmp / ".claude/skills/demo-write/SKILL.md").write_text(SKILL, encoding="utf-8")
        (self.tmp / ".claude/agents/reviewer.md").write_text(AGENT_RO, encoding="utf-8")
        (self.tmp / ".claude/agents/writer.md").write_text(AGENT_RW, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_sync(self, *args):
        return cs.main(["--root", str(self.tmp), *args])

    def test_skill_conversion(self):
        self.run_sync()
        out = (self.tmp / ".agents/skills/demo-write/SKILL.md").read_text(encoding="utf-8")
        meta, body = cs.split_front_matter(out)
        self.assertEqual(set(meta), {"name", "description"})
        self.assertNotIn("$ARGUMENTS", out)
        self.assertIn("格式：<PRD-ID>", out)
        self.assertIn("gate <参数>", out)
        self.assertIn("# $demo-write：示例", out)
        self.assertIn("`$demo-write` 或 $demo-write", out)
        self.assertIn("docs/demo-write/x.md", out)
        self.assertIn("`scripts/demo-write`", out)
        self.assertIn("派生（spawn）`product`", out)
        self.assertIn("请勿手改", out)

    def test_agent_conversion_and_readonly(self):
        self.run_sync()
        ro = tomllib.loads((self.tmp / ".codex/agents/reviewer.toml").read_text(encoding="utf-8"))
        rw = tomllib.loads((self.tmp / ".codex/agents/writer.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(ro), {"name", "description", "developer_instructions"})
        self.assertEqual(ro["description"], '只读评审 "Agent"。')
        self.assertIn("只读角色", ro["developer_instructions"])
        self.assertNotIn("只读角色", rw["developer_instructions"])
        self.assertIn("$demo-write", ro["developer_instructions"])

    def test_check_detects_drift_and_stale(self):
        self.assertEqual(self.run_sync("--check"), 1)
        self.run_sync()
        self.assertEqual(self.run_sync("--check"), 0)
        (self.tmp / ".codex/agents/old.toml").write_text("name = 'old'\n", encoding="utf-8")
        self.assertEqual(self.run_sync("--check"), 1)
        self.run_sync()
        self.assertFalse((self.tmp / ".codex/agents/old.toml").exists())
        (self.tmp / ".claude/agents/reviewer.md").write_text(AGENT_RO + "\n新增一行\n", encoding="utf-8")
        self.assertEqual(self.run_sync("--check"), 1)

    def test_triple_quote_rejected(self):
        with self.assertRaises(ValueError):
            cs.convert_agent(AGENT_RO + "\n'''\n", [], "x")

    def test_python_helper_is_runnable_and_removed_when_source_is_deleted(self):
        import subprocess
        source = self.tmp / ".claude/skills/demo-write/scripts/helper.py"
        source.parent.mkdir()
        source.write_text('print("独立启动")\n', encoding="utf-8")
        target = self.tmp / ".agents/skills/demo-write/scripts/helper.py"
        self.assertEqual(self.run_sync(), 0)
        result = subprocess.check_output([sys.executable, str(target)], text=True)
        self.assertEqual(result.strip(), "独立启动")
        source.unlink()
        self.assertEqual(self.run_sync("--check"), 1)
        self.assertEqual(self.run_sync(), 0)
        self.assertFalse(target.exists())

    def test_explicit_skill_and_companion_files_round_trip(self):
        source = self.tmp / ".claude/skills/demo-write"
        target = self.tmp / ".agents/skills/demo-write"
        (source / "SKILL.md").write_text(
            SKILL.replace("argument-hint:", "disable-model-invocation: true\nargument-hint:"),
            encoding="utf-8")
        (source / "agents").mkdir()
        (source / "agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")
        (source / "tests.md").write_text("示例\n", encoding="utf-8")
        self.assertEqual(self.run_sync(), 0)
        self.assertNotIn("disable-model-invocation", (target / "SKILL.md").read_text(encoding="utf-8"))
        self.assertNotIn("自动匹配", (target / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("allow_implicit_invocation: false", (target / "agents/openai.yaml").read_text(encoding="utf-8"))
        self.assertIn("示例", (target / "tests.md").read_text(encoding="utf-8"))
        (source / "tests.md").unlink()
        self.assertEqual(self.run_sync("--check"), 1)
        self.assertEqual(self.run_sync(), 0)
        self.assertFalse((target / "tests.md").exists())


class RepoInSyncTest(unittest.TestCase):
    """本仓库的 Codex 执行层必须与 .claude/ 同步，配置文件必须合法。"""

    def test_repo_generated_files_in_sync(self):
        self.assertEqual(cs.main(["--root", str(ROOT), "--check"]), 0)

    def test_codex_hooks_json_valid(self):
        hooks = json.loads((ROOT / ".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertIn("PreToolUse", hooks)
        self.assertIn("guard.py", hooks["PreToolUse"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
