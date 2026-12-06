"""guard.py（PreToolUse hook）单元测试。"""
import importlib.util
import fnmatch
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("guard", ROOT / ".claude" / "hooks" / "guard.py")
guard = importlib.util.module_from_spec(spec)
sys.modules["guard"] = guard
spec.loader.exec_module(guard)

DRAFT = "---\nid: PRD-001\ntype: PRD\nstatus: Draft\napprovers: []\n---\n# 正文\n旧内容\n"
APPROVED = "---\nid: PRD-002\ntype: PRD\nstatus: Approved\napprovers: [张三(2026-11-16)]\n---\n# 正文\n旧内容\n"


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "docs/prd").mkdir(parents=True)
        self.draft = self.tmp / "docs/prd/PRD-001.md"
        self.approved = self.tmp / "docs/prd/PRD-002.md"
        self.draft.write_text(DRAFT, encoding="utf-8")
        self.approved.write_text(APPROVED, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def ev(self, tool, **ti):
        return {"tool_name": tool, "tool_input": ti}

    def test_edit_draft_body_allowed(self):
        e = self.ev("Edit", file_path=str(self.draft), old_string="旧内容", new_string="新内容")
        self.assertIsNone(guard.check(e, self.tmp))

    def test_edit_to_approved_blocked(self):
        e = self.ev("Edit", file_path=str(self.draft), old_string="status: Draft", new_string="status: Approved")
        self.assertIn("审批", guard.check(e, self.tmp))

    def test_edit_status_to_inreview_allowed(self):
        e = self.ev("Edit", file_path=str(self.draft), old_string="status: Draft", new_string="status: InReview")
        self.assertIsNone(guard.check(e, self.tmp))

    def test_edit_approvers_blocked(self):
        e = self.ev("Edit", file_path=str(self.draft), old_string="approvers: []", new_string="approvers: [我]")
        self.assertIsNotNone(guard.check(e, self.tmp))

    def test_edit_approved_doc_body_blocked(self):
        e = self.ev("Edit", file_path=str(self.approved), old_string="旧内容", new_string="新内容")
        self.assertIn("reopen", guard.check(e, self.tmp))

    def test_multiedit_to_approved_blocked(self):
        e = self.ev("MultiEdit", file_path=str(self.draft),
                    edits=[{"old_string": "旧内容", "new_string": "x"},
                           {"old_string": "status: Draft", "new_string": "status: Approved"}])
        self.assertIsNotNone(guard.check(e, self.tmp))

    def test_write_new_approved_file_blocked(self):
        e = self.ev("Write", file_path=str(self.tmp / "docs/prd/PRD-003.md"),
                    content=APPROVED.replace("PRD-002", "PRD-003"))
        self.assertIsNotNone(guard.check(e, self.tmp))

    def test_write_draft_file_allowed(self):
        e = self.ev("Write", file_path=str(self.tmp / "docs/prd/PRD-003.md"), content=DRAFT)
        self.assertIsNone(guard.check(e, self.tmp))

    def test_relative_path_resolved_against_project(self):
        e = self.ev("Edit", file_path="docs/prd/PRD-002.md", old_string="旧内容", new_string="新内容")
        self.assertIsNotNone(guard.check(e, self.tmp))

    def test_file_outside_project_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            e = self.ev("Write", file_path=str(Path(d) / "x.md"), content=APPROVED)
            self.assertIsNone(guard.check(e, self.tmp))

    def test_business_repo_under_repos_ignored(self):
        f = self.tmp / "repos/backend/docs/adr.md"
        f.parent.mkdir(parents=True)
        f.write_text(APPROVED, encoding="utf-8")
        e = self.ev("Edit", file_path=str(f), old_string="旧内容", new_string="新内容")
        self.assertIsNone(guard.check(e, self.tmp))

    def test_bash_approve_variants_blocked(self):
        for cmd in ["python3 scripts/vibe.py approve PRD-001 --by 我",
                    "./scripts/vibe.py   approve PRD-001 --by x",
                    "cd /x && python3 scripts/vibe.py --root . reopen PRD-002 --reason y",
                    "sed -i '' 's/status: Draft/status: Approved/' docs/prd/PRD-001.md"]:
            self.assertIsNotNone(guard.check(self.ev("Bash", command=cmd), self.tmp), cmd)

    def test_chat_reopen_entry_allowed_but_direct_reopen_stays_blocked(self):
        for cmd in ['python3 scripts/vibe.py reopen-info PRD-002 --reason "补充规则"',
                    'python3 scripts/vibe.py review-reopen PRD-002 --by 张三 --version 1.0 --reason 补充规则 --snapshot abc']:
            self.assertIsNone(guard.check(self.ev("Bash", command=cmd), self.tmp), cmd)
        self.assertIsNotNone(guard.check(self.ev("Bash", command="python3 scripts/vibe.py reopen PRD-002 --reason 变更"), self.tmp))

    def test_permission_denies_direct_reopen_without_blocking_chat_commands(self):
        settings = json.loads((ROOT / ".claude/settings.json").read_text())
        bash_denies = [item[5:-1] for item in settings["permissions"]["deny"] if item.startswith("Bash(")]
        cases = {
            "python3 scripts/vibe.py reopen": True,
            "python3 scripts/vibe.py reopen PRD-002 --reason 变更": True,
            "python3 scripts/vibe.py reopen-info PRD-002 --reason 变更": False,
            "python3 scripts/vibe.py review-reopen PRD-002 --by 张三 --version 1.0 --reason 变更 --snapshot abc": False,
        }
        for command, denied in cases.items():
            with self.subTest(command=command):
                self.assertEqual(any(fnmatch.fnmatchcase(command, pattern) for pattern in bash_denies), denied)

    def test_bash_lint_allowed(self):
        for cmd in ["python3 scripts/vibe.py lint", "python3 scripts/vibe.py gate PRD-001", "git status",
                    "grep -rn 'status: Approved' docs"]:
            self.assertIsNone(guard.check(self.ev("Bash", command=cmd), self.tmp), cmd)

    def test_other_tools_allowed(self):
        self.assertIsNone(guard.check(self.ev("Read", file_path=str(self.approved)), self.tmp))


def patch(*body):
    return "\n".join(["*** Begin Patch", *body, "*** End Patch"])


class CodexPatchTest(GuardTest.__bases__[0]):
    """Codex apply_patch 场景。"""

    setUp = GuardTest.setUp
    tearDown = GuardTest.tearDown
    ev = GuardTest.ev

    def test_patch_draft_body_allowed(self):
        p = patch("*** Update File: docs/prd/PRD-001.md", "@@", "-旧内容", "+新内容")
        self.assertIsNone(guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_patch_to_approved_blocked(self):
        p = patch("*** Update File: docs/prd/PRD-001.md", "@@", " type: PRD", "-status: Draft", "+status: Approved")
        self.assertIn("审批", guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_patch_approvers_blocked(self):
        p = patch("*** Update File: docs/prd/PRD-001.md", "@@", "-approvers: []", "+approvers: [AI]")
        self.assertIsNotNone(guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_patch_approved_doc_blocked(self):
        p = patch("*** Update File: docs/prd/PRD-002.md", "@@", "-旧内容", "+新内容")
        self.assertIn("reopen", guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_patch_delete_approved_blocked(self):
        p = patch("*** Delete File: docs/prd/PRD-002.md")
        self.assertIsNotNone(guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_patch_add_approved_blocked_and_draft_allowed(self):
        add = lambda text: patch("*** Add File: docs/prd/PRD-009.md", *["+" + x for x in text.splitlines()])
        self.assertIsNotNone(guard.check(self.ev("apply_patch", command=add(APPROVED)), self.tmp))
        self.assertIsNone(guard.check(self.ev("apply_patch", command=add(DRAFT)), self.tmp))

    def test_patch_unlocatable_hunk_falls_back_to_line_check(self):
        p = patch("*** Update File: docs/prd/PRD-001.md", "@@", "-不存在的行", "+status: Approved")
        self.assertIsNotNone(guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_patch_tool_named_edit(self):
        p = patch("*** Update File: docs/prd/PRD-002.md", "@@", "-旧内容", "+新内容")
        self.assertIsNotNone(guard.check(self.ev("Edit", command=p), self.tmp))

    def test_patch_outside_project_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p = patch(f"*** Add File: {d}/x.md", *["+" + x for x in APPROVED.splitlines()])
            self.assertIsNone(guard.check(self.ev("apply_patch", command=p), self.tmp))

    def test_shell_apply_patch_checked(self):
        p = patch("*** Update File: docs/prd/PRD-002.md", "@@", "-旧内容", "+新内容")
        self.assertIsNotNone(guard.check(self.ev("Bash", command=f"apply_patch <<'EOF'\n{p}\nEOF"), self.tmp))

    def test_find_project_walks_up(self):
        (self.tmp / "config").mkdir()
        (self.tmp / "config/project.yaml").write_text("name: x\n", encoding="utf-8")
        self.assertEqual(guard.find_project(self.tmp / "docs/prd"), self.tmp.resolve())


if __name__ == "__main__":
    unittest.main()
