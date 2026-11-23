"""vibe_framework.py 单元测试：python3 -m unittest discover tests -v"""
import importlib.util
import sys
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

    def test_missing_or_unpaired(self):
        self.assertIsNone(vf.split_block("无标记\n"))
        self.assertIsNone(vf.split_block("<!-- vibe:begin -->\n只有开始\n"))


if __name__ == "__main__":
    unittest.main()
