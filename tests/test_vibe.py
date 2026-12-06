"""vibe.py 单元测试：python3 -m unittest discover tests -v"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("vibe", ROOT / "scripts" / "vibe.py")
vibe = importlib.util.module_from_spec(spec)
sys.modules["vibe"] = vibe
spec.loader.exec_module(vibe)


def fm(**kw):
    lines = ["---"]
    for k, v in kw.items():
        if isinstance(v, list):
            v = "[" + ", ".join(v) + "]"
        lines.append(f"{k}: {v}")
    lines.append("---")
    return "\n".join(lines) + "\n"


PRD_BODY = """
# PRD
## 1. 背景与目标
## 2. 成功指标
## 3. 角色与场景
## 4. 功能范围
## 5. 功能需求
### FR-001：数据来源配置
### FR-002：历史兼容
## 6. 业务规则
## 7. 状态模型
## 8. 异常与边界
## 9. 验收标准
#### AC-001（FR-001，P0）：默认
#### AC-002（FR-002，P1）：兼容
## 10. 非功能需求
## 11. 依赖与风险
## 12. 待确认事项
| 编号 | 问题 | 负责人 | 状态 | 结论 |
|---|---|---|---|---|
{tbd}
"""

TRD_SECTIONS = ["设计目标", "现状分析", "影响范围", "总体设计", "详细设计", "接口契约", "数据设计",
                "异常处理", "兼容性", "安全设计", "测试设计", "发布与回滚", "需求追踪", "备选方案", "待确认事项"]


def trd_body(tds):
    parts = [f"## {s}" for s in TRD_SECTIONS]
    detail = "\n".join(f"### {td}：设计\n关联需求：{frs}\n" for td, frs in tds)
    idx = parts.index("## 详细设计")
    parts.insert(idx + 1, detail)
    return "\n".join(parts) + "\n"


TASK_BODY = "### 交付行为\n\n查询可用栏目。\n\n### 验收标准\n\n- [ ] 可查询栏目\n"


def test_body(rows):
    head = "## 测试范围\n## 测试策略\n## 测试用例\n| 用例 | 需求 | 场景 | 步骤 | 预期 | 结果 |\n|---|---|---|---|---|---|\n"
    return head + "\n".join(rows) + "\n## 测试结果\n## 结论\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "config").mkdir()
        (self.tmp / "config" / "project.yaml").write_text("project: demo\n", encoding="utf-8")
        (self.tmp / "config" / "repositories.yaml").write_text(
            "repositories:\n  demo-backend:\n    owner_agent: backend-dev\n  demo-frontend:\n    owner_agent: frontend-dev\n", encoding="utf-8")
        shutil.copytree(ROOT / "templates", self.tmp / "templates")
        self.task_sections = {}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def prd(self, status="Approved", approvers=("张三",), tbd=""):
        return self.write("docs/prd/PRD-001.md", fm(id="PRD-001", title="栏目", type="PRD", status=status,
                                                    owner="product", approvers=list(approvers), refs=[],
                                                    track="full", updated="2026-11-16") + PRD_BODY.format(tbd=tbd))

    def trd(self, status="Draft", tds=(("TD-001-01", "FR-001"), ("TD-001-02", "FR-002")), approvers=()):
        return self.write("docs/trd/TRD-001.md", fm(id="TRD-001", title="栏目方案", type="TRD", status=status,
                                                    owner="architect", approvers=list(approvers), refs=["PRD-001"],
                                                    updated="2026-11-16") + trd_body(tds))

    def ticket(self, ident, *, blockers=(), status="Todo", covers=("TD-001-01",),
               repos=("demo-backend", "demo-frontend")):
        self.task_sections[ident] = (
            f"## {ident}：查询栏目\n\n"
            + fm(id=ident, title="查询栏目", type="TASK", status=status, owner="orchestrator",
                 covers=list(covers), repos=list(repos), blocked_by=list(blockers), updated="2026-11-23")
            + "\n" + TASK_BODY
        )
        header = fm(verification="Pending", verification_result='""') + "\n# TRD-001 任务清单\n\n"
        return self.write("tasks/TRD-001-tasks.md", header + "\n".join(self.task_sections.values()))


class FrontMatterTest(unittest.TestCase):
    def test_parse_scalars_lists_and_comments(self):
        meta, body = vibe.parse_front_matter(
            "---\nid: PRD-001\nrefs: [BRD-001, BRD-002]\napprovers: []\nstatus: Draft   # 注释\n---\n正文\n")
        self.assertEqual(meta["id"], "PRD-001")
        self.assertEqual(meta["refs"], ["BRD-001", "BRD-002"])
        self.assertEqual(meta["approvers"], [])
        self.assertEqual(meta["status"], "Draft")
        self.assertEqual(body.strip(), "正文")

    def test_missing_front_matter(self):
        meta, body = vibe.parse_front_matter("# 标题\n")
        self.assertEqual(meta, {})
        self.assertEqual(body, "# 标题\n")


class RootTest(Base):
    def test_find_root_walks_up(self):
        sub = self.tmp / "docs" / "prd"
        sub.mkdir(parents=True)
        self.assertEqual(vibe.find_root(sub), self.tmp.resolve())

    def test_find_root_error(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(vibe.VibeError):
                vibe.find_root(Path(d))


class LintTest(Base):
    def test_clean_project_has_no_issues(self):
        self.prd()
        self.trd()
        self.write("docs/README.md", "# 无 front matter 的说明文件\n")
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_duplicate_id(self):
        self.prd()
        self.write("docs/prd/PRD-001-copy.md", (self.tmp / "docs/prd/PRD-001.md").read_text(encoding="utf-8"))
        self.assertTrue(any("重复" in i for i in vibe.lint(self.tmp)))

    def test_missing_ref(self):
        self.write("docs/trd/TRD-001.md", fm(id="TRD-001", title="x", type="TRD", status="Draft", owner="a",
                                             refs=["PRD-009"], updated="2026-11-16") + trd_body([]))
        self.assertTrue(any("PRD-009" in i for i in vibe.lint(self.tmp)))

    def test_approved_without_approvers(self):
        self.prd(approvers=())
        self.assertTrue(any("approvers" in i for i in vibe.lint(self.tmp)))

    def test_missing_section(self):
        self.write("docs/adr/ADR-0001.md", fm(id="ADR-0001", title="x", type="ADR", status="Draft", owner="a",
                                              updated="2026-11-16") + "## 背景\n## 决策\n")
        issues = vibe.lint(self.tmp)
        self.assertTrue(any("备选方案" in i for i in issues))
        self.assertTrue(any("后果" in i for i in issues))

    def test_fr_without_ac(self):
        p = self.prd()
        p.write_text(p.read_text(encoding="utf-8").replace("#### AC-002（FR-002，P1）：兼容\n", ""), encoding="utf-8")
        self.assertTrue(any("FR-002" in i and "AC" in i for i in vibe.lint(self.tmp)))

    def test_bad_status_and_id_mismatch(self):
        self.write("docs/prd/PRD-002.md", fm(id="PRD-003", title="x", type="PRD", status="Done", owner="a",
                                             updated="2026-11-16") + PRD_BODY.format(tbd=""))
        issues = vibe.lint(self.tmp)
        self.assertTrue(any("状态" in i for i in issues))
        self.assertTrue(any("文件名" in i for i in issues))

    def test_ids_in_code_fence_ignored(self):
        p = self.prd()
        p.write_text(p.read_text(encoding="utf-8") + "\n```\n### FR-009：示例\n```\n", encoding="utf-8")
        self.assertEqual(vibe.lint(self.tmp), [])


class PrdQualityTest(Base):
    """PRD 写作检查：AC 优先级、正文未决标记、模糊词；已定稿文档豁免。"""

    def draft_prd(self, extra="", replace=None):
        p = self.prd(status="InReview", approvers=())
        text = p.read_text(encoding="utf-8")
        if replace:
            text = text.replace(*replace)
        p.write_text(text + extra, encoding="utf-8")
        return [i for i in vibe.lint(self.tmp) if "PRD-001" in i]

    def test_clean_draft_passes(self):
        self.assertEqual(self.draft_prd(), [])

    def test_ac_without_priority(self):
        issues = self.draft_prd(replace=("#### AC-001（FR-001，P0）", "#### AC-001（FR-001）"))
        self.assertTrue(any("AC-001" in i and "优先级" in i for i in issues))

    def test_unresolved_markers_in_body(self):
        body = ("## 13. 补充\n通知渠道 TBC\n是否分页？\nTODO 补充\n待确认：时间窗\n")
        issues = self.draft_prd(extra=body)
        for word in ["TBC", "？", "TODO", "待确认"]:
            self.assertTrue(any(f"「{word}」" in i for i in issues), word)

    def test_unresolved_allowed_in_tbd_table_code_url_and_refs(self):
        body = ("| TBD-001 | 是否分页？ | 产品 | Closed | 不分页 |\n"
                "## 13. 补充\n见 TBD-001；搜索地址 `/search?q=x`，参考 https://a.com/s?q=1\n")
        self.assertEqual(self.draft_prd(extra=body), [])

    def test_vague_words_in_requirement_sections(self):
        issues = self.draft_prd(replace=("### FR-002：历史兼容", "### FR-002：历史兼容\n系统应合理处理历史数据"))
        self.assertTrue(any("模糊词「合理」" in i for i in issues))

    def test_vague_words_allowed_in_background(self):
        issues = self.draft_prd(replace=("## 1. 背景与目标", "## 1. 背景与目标\n现有流程不够灵活"))
        self.assertEqual(issues, [])

    def test_new_sections_required_for_draft(self):
        issues = self.draft_prd(replace=("## 7. 状态模型\n", ""))
        self.assertTrue(any("状态模型" in i for i in issues))

    def test_frozen_prd_exempt_from_new_checks(self):
        p = self.prd()  # Approved
        text = p.read_text(encoding="utf-8").replace("## 2. 成功指标\n", "").replace("（FR-001，P0）", "（FR-001）")
        p.write_text(text + "## 13. 补充\n通知渠道 TBC\n", encoding="utf-8")
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_lite_prd_checks_priority(self):
        self.write("docs/prd/PRD-002.md", fm(id="PRD-002", title="x", type="PRD", status="Draft", owner="a",
                                             track="lite", updated="2026-11-16")
                   + "## 1. 需求描述\n### FR-001：x\n## 2. 验收标准\n#### AC-001（FR-001）：x\n## 3. 待确认事项\n")
        self.assertTrue(any("PRD-002" in i and "优先级" in i for i in vibe.lint(self.tmp)))


class TrdStructureTest(Base):
    """新旧 TRD 结构兼容，章节简化不削弱需求与任务覆盖。"""

    def design(self, *, lite=False, body=None):
        self.prd()
        meta = dict(id="TRD-001", title="方案", type="TRD", status="Approved",
                    owner="architect", approvers=["李四"], refs=["PRD-001"],
                    repos=["demo-backend"], updated="2026-11-26")
        if lite:
            meta["track"] = "lite"
        if body is None:
            body = ("## 现状与目标\n## 影响范围\n## 详细设计\n"
                    "### TD-001-01 查询\nFR-001、FR-002\n"
                    "### TD-001-02 工程配置\n技术目标：提供构建入口。\n"
                    "## 实施与验证\n复用仓库构建检查。\n")
        return self.write("docs/trd/TRD-001.md", fm(**meta) + body)

    def test_new_structure_allows_omitting_inapplicable_chapters(self):
        self.design()
        self.assertEqual(vibe.lint(self.tmp), [])
        self.assertEqual(vibe.gate(self.tmp, "TRD-001", ready=True), [])

    def test_design_scope_heading_accepts_standard_and_lite_documents(self):
        """范围章改名后，两种模板仍可校验并进入任务阶段。"""
        for lite in (False, True):
            with self.subTest(lite=lite):
                body = ("## 改动方案\n### TD-001-01 查询\nFR-001、FR-002\n"
                        "## 设计范围\n## 测试要点\n") if lite else (
                        "## 现状与目标\n## 设计范围\n## 详细设计\n"
                        "### TD-001-01 查询\nFR-001、FR-002\n## 实施与验证\n")
                self.design(lite=lite, body=body)
                self.assertEqual(vibe.lint(self.tmp), [])
                self.assertEqual(vibe.gate(self.tmp, "TRD-001", ready=True), [])

    def test_optional_pending_section_does_not_select_legacy_full_structure(self):
        p = self.design()
        p.write_text(p.read_text() + "## 待确认事项\n无。\n", encoding="utf-8")
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_lite_card_does_not_require_recovery_or_pending_sections(self):
        self.design(lite=True, body="## 改动方案\n### TD-001-01 查询\nFR-001、FR-002\n"
                    "## 影响范围\n## 接口设计\n引用已有契约。\n## 测试要点\n")
        self.assertEqual(vibe.lint(self.tmp), [])
        self.assertEqual(vibe.gate(self.tmp, "TRD-001", ready=True), [])

    def test_missing_core_design_is_still_rejected(self):
        self.design(body="## 现状与目标\n## 影响范围\n## 实施与验证\n")
        self.assertTrue(any("详细设计" in issue for issue in vibe.lint(self.tmp)))

    def test_technical_goal_does_not_replace_business_requirement_coverage(self):
        p = self.design()
        p.write_text(p.read_text().replace("FR-001、FR-002", "FR-001"), encoding="utf-8")
        self.assertTrue(any("FR-002" in issue for issue in vibe.gate(self.tmp, "TRD-001")))

    def test_technical_design_still_requires_task_coverage(self):
        self.design()
        self.ticket("TASK-001", repos=("demo-backend",))
        _, issues = vibe.ticket_batch(self.tmp, "TRD-001", vibe.scan(self.tmp),
                                      vibe.index(vibe.scan(self.tmp)))
        self.assertTrue(any("TD-001-02 没有任务卡覆盖" in issue for issue in issues))

    def test_previous_default_and_full_structures_remain_valid(self):
        self.prd()
        self.trd()
        self.assertEqual(vibe.lint(self.tmp), [])
        self.design(body="## 现状分析\n## 影响范围\n## 详细设计\n"
                    "### TD-001-01 查询\nFR-001、FR-002\n## 验证要点\n")
        self.assertEqual(vibe.lint(self.tmp), [])
        self.assertEqual(vibe.gate(self.tmp, "TRD-001", ready=True), [])


class GateTest(Base):
    def test_trd_gate_passes(self):
        self.prd()
        self.trd()
        self.assertEqual(vibe.gate(self.tmp, "TRD-001"), [])

    def test_trd_gate_fails_when_prd_not_approved(self):
        self.prd(status="Draft", approvers=())
        self.trd()
        self.assertTrue(any("PRD-001" in f for f in vibe.gate(self.tmp, "TRD-001")))

    def test_trd_gate_fails_on_uncovered_fr(self):
        self.prd()
        self.trd(tds=(("TD-001-01", "FR-001"),))
        self.assertTrue(any("FR-002" in f for f in vibe.gate(self.tmp, "TRD-001")))

    def test_gate_fails_on_open_tbd(self):
        self.prd(status="Draft", approvers=(), tbd="| TBD-001 | 超时怎么办 | 产品 | Open | |")
        self.assertTrue(any("TBD-001" in f for f in vibe.gate(self.tmp, "PRD-001")))

    def test_closed_tbd_is_fine(self):
        self.prd(status="Draft", approvers=(), tbd="| TBD-001 | 超时怎么办 | 产品 | Closed | 展示错误态 |")
        self.assertEqual(vibe.gate(self.tmp, "PRD-001"), [])

    def test_task_gate_requires_repo_and_covers(self):
        self.prd()
        self.trd(status="Approved", approvers=("李四",))
        self.ticket("TASK-001", repos=(), covers=())
        fails = vibe.gate(self.tmp, "TASK-001")
        self.assertTrue(any("repo" in f for f in fails))
        self.assertTrue(any("covers" in f for f in fails))

    def test_test_gate(self):
        self.prd()
        self.write("docs/testing/TEST-001.md", fm(id="TEST-001", title="t", type="TEST", status="Draft", owner="qa",
                                                  refs=["PRD-001"], updated="2026-11-16")
                   + test_body(["| TC-001 | FR-001 | a | b | c | 通过 |", "| TC-002 | FR-001 | a | b | c | 未执行 |"]))
        fails = vibe.gate(self.tmp, "TEST-001")
        self.assertTrue(any("FR-002" in f for f in fails))
        self.assertTrue(any("TC-002" in f for f in fails))

    def test_unknown_id(self):
        self.assertTrue(vibe.gate(self.tmp, "PRD-404"))


class ApproveReopenTest(Base):
    def review_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "vibe.py"), "--root", str(self.tmp), *args],
            capture_output=True, text=True,
        )

    def test_review_approval_requires_configured_approver_and_current_snapshot(self):
        self.write("config/project.yaml", "project: demo\napprover_G1: 张三\n")
        path = self.prd(status="Draft", approvers=())
        review = self.review_cli("review-info", "PRD-001")
        self.assertEqual(review.returncode, 0, review.stderr)
        snapshot = review.stdout.splitlines()[-1].split()[-1]
        args = ("review-approve", "PRD-001", "--snapshot", snapshot, "--by")
        original = path.read_text(encoding="utf-8")
        self.assertNotEqual(self.review_cli(*args, "李四").returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), original)
        path.write_text(original + "\n正文有更新\n", encoding="utf-8")
        self.assertNotEqual(self.review_cli(*args, "张三").returncode, 0)
        self.assertEqual(vibe.parse_front_matter(path.read_text(encoding="utf-8"))[0]["status"], "Draft")

        snapshot = self.review_cli("review-info", "PRD-001").stdout.splitlines()[-1].split()[-1]
        args = ("review-approve", "PRD-001", "--snapshot", snapshot, "--by", "张三")
        result = self.review_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(vibe.gate(self.tmp, "PRD-001", ready=True), [])
        approved = path.read_text(encoding="utf-8")
        self.assertNotEqual(self.review_cli(*args).returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), approved)

    def test_trd_review_approval_rechecks_upstream_prd(self):
        self.write("config/project.yaml", "project: demo\napprover_G3: 李四\n")
        prd = self.prd()
        trd = self.trd()
        trd.write_text(vibe.set_meta(trd.read_text(encoding="utf-8"), "repos", "[demo-backend]"), encoding="utf-8")
        review = self.review_cli("review-info", "TRD-001")
        self.assertEqual(review.returncode, 0, review.stderr)
        snapshot = review.stdout.splitlines()[-1].split()[-1]
        prd.write_text(prd.read_text(encoding="utf-8") + "\n需求有更新\n", encoding="utf-8")
        result = self.review_cli("review-approve", "TRD-001", "--snapshot", snapshot, "--by", "李四")
        self.assertIn("重新评审", result.stderr)
        self.assertEqual(vibe.parse_front_matter(trd.read_text(encoding="utf-8"))[0]["status"], "Draft")
        review = self.review_cli("review-info", "TRD-001")
        self.assertEqual(review.returncode, 0, review.stderr)
        refreshed = review.stdout.splitlines()[-1].split()[-1]
        result = self.review_cli("review-approve", "TRD-001", "--snapshot", refreshed, "--by", "李四")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(vibe.gate(self.tmp, "TRD-001", ready=True), [])

    def test_approve_sets_status_and_approver(self):
        self.prd()
        p = self.trd()
        vibe.approve(self.tmp, "TRD-001", "李四")
        meta, _ = vibe.parse_front_matter(p.read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "Approved")
        self.assertTrue(meta["approvers"][0].startswith("李四"))
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_approve_refuses_when_gate_fails(self):
        self.prd(status="Draft", approvers=())
        self.trd()
        with self.assertRaises(vibe.VibeError):
            vibe.approve(self.tmp, "TRD-001", "李四")

    def test_approve_refuses_task(self):
        self.ticket("TASK-001")
        with self.assertRaises(vibe.VibeError):
            vibe.approve(self.tmp, "TASK-001", "x")

    def reopen_args(self, ident="PRD-001", reason="补充超时规则"):
        info = self.review_cli("reopen-info", ident, "--reason", reason)
        self.assertEqual(info.returncode, 0, info.stderr)
        snapshot = info.stdout.splitlines()[-1].split()[-1]
        return ["review-reopen", ident, "--by", "张三" if ident.startswith("PRD") else "李四",
                "--version", "未声明版本", "--reason", reason, "--snapshot", snapshot]

    def test_chat_reopen_records_confirmed_decision_and_preserves_approval_history(self):
        self.write("config/project.yaml", "approver_G1: 张三\napprover_G3: 李四\n")
        for ident, path in [("PRD-001", self.prd()), ("TRD-001", self.trd(status="Approved", approvers=("李四",)))]:
            with self.subTest(ident=ident):
                original = path.read_text(encoding="utf-8")
                args = self.reopen_args(ident)
                self.assertEqual(path.read_text(encoding="utf-8"), original)
                result = self.review_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = path.read_text(encoding="utf-8")
                meta, _ = vibe.parse_front_matter(text)
                self.assertEqual(meta["status"], "Draft")
                self.assertEqual(meta["version"], "1.1")
                self.assertIn("补充超时规则", text)
                self.assertIn("原版本：未声明版本", text)
                self.assertIn("确认人：" + args[3], text)
                self.assertEqual(meta["approvers"], vibe.parse_front_matter(original)[0]["approvers"])
                self.assertNotEqual(self.review_cli(*args).returncode, 0)
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_chat_reopen_rejects_changed_identity_version_reason_or_snapshot_without_writes(self):
        self.write("config/project.yaml", "approver_G1: 张三\n")
        path = self.prd()
        original = path.read_text(encoding="utf-8")
        args = self.reopen_args()
        for option, value in [("--by", "李四"), ("--version", "1.0"),
                              ("--reason", "修改分页规则"), ("--snapshot", "stale")]:
            with self.subTest(option=option):
                changed = args.copy()
                changed[changed.index(option) + 1] = value
                self.assertNotEqual(self.review_cli(*changed).returncode, 0)
                self.assertEqual(path.read_text(encoding="utf-8"), original)
        for text in [original + "\n正文有更新\n", vibe.set_meta(original, "version", "2.0")]:
            path.write_text(text, encoding="utf-8")
            self.assertNotEqual(self.review_cli(*args).returncode, 0)
            self.assertEqual(path.read_text(encoding="utf-8"), text)
        path.write_text(original, encoding="utf-8")
        self.write("config/project.yaml", "approver_G1: 王五\n")
        self.assertNotEqual(self.review_cli(*args).returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_chat_reopen_supports_declared_version_without_requiring_old_gate_to_pass(self):
        self.write("config/project.yaml", "approver_G1: 张三\n")
        path = self.prd(tbd="| TBD-001 | 待修改 | 产品 | Open | |")
        path.write_text(vibe.set_meta(path.read_text(), "version", "2.3"), encoding="utf-8")
        args = self.reopen_args()
        args[args.index("--version") + 1] = "2.3"
        result = self.review_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(vibe.parse_front_matter(path.read_text())[0]["version"], "2.4")
        self.assertIn("原版本：2.3", path.read_text())

    def test_chat_reopen_rejects_missing_owner_invalid_reason_state_type_and_version(self):
        path = self.prd()
        original = path.read_text()
        for config in ["", "approver_G1: 产品负责人\n", "approver_G1: 张三|冒名\n"]:
            self.write("config/project.yaml", config)
            result = self.review_cli("reopen-info", "PRD-001", "--reason", "变更")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(path.read_text(), original)
        self.write("config/project.yaml", "approver_G1: 张三\n")
        for reason in ["", "  ", "变更\n伪造记录", "变更|伪造列"]:
            self.assertNotEqual(self.review_cli("reopen-info", "PRD-001", "--reason", reason).returncode, 0)
            self.assertEqual(path.read_text(), original)
        for field, value in [("status", "Draft"), ("status", "InReview"), ("type", "TEST"), ("version", "bad")]:
            text = vibe.set_meta(original, field, value)
            path.write_text(text, encoding="utf-8")
            self.assertNotEqual(self.review_cli("reopen-info", "PRD-001", "--reason", "变更").returncode, 0)
            self.assertEqual(path.read_text(), text)

    def test_reopen(self):
        p = self.prd()
        vibe.reopen(self.tmp, "PRD-001", "补充超时规则")
        text = p.read_text(encoding="utf-8")
        meta, _ = vibe.parse_front_matter(text)
        self.assertEqual(meta["status"], "Draft")
        self.assertEqual(meta["version"], "1.1")
        self.assertIn("补充超时规则", text)

    def test_reopen_requires_approved(self):
        self.prd(status="Draft", approvers=())
        with self.assertRaises(vibe.VibeError):
            vibe.reopen(self.tmp, "PRD-001", "x")


class NewDocTest(Base):
    def test_new_increments_id_and_passes_lint(self):
        p1 = vibe.new_doc(self.tmp, "PRD", "第一个需求")
        p2 = vibe.new_doc(self.tmp, "PRD", "第二个需求", refs=["PRD-001"])
        self.assertEqual(p1.name, "PRD-001.md")
        self.assertEqual(p2.name, "PRD-002.md")
        text = p2.read_text(encoding="utf-8")
        self.assertIn("第二个需求", text)
        self.assertNotIn("{{", text)
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_new_trd_td_prefix(self):
        trd = vibe.new_doc(self.tmp, "TRD", "方案")
        self.assertIn("TD-001-01", trd.read_text(encoding="utf-8"))

    def test_new_templates_lint_clean(self):
        vibe.new_doc(self.tmp, "API", "接口")
        vibe.new_doc(self.tmp, "PRD", "轻量", lite=True)
        vibe.new_doc(self.tmp, "TRD", "轻量", lite=True)
        self.assertEqual(vibe.lint(self.tmp), [])

    def test_new_task_requires_a_trd(self):
        with self.assertRaisesRegex(vibe.VibeError, "TRD"):
            vibe.new_doc(self.tmp, "TASK", "任务")

    def test_new_rejects_retired_document_types(self):
        for kind in ["BRD", "UXD", "ADR", "TEST", "BUG", "REL", "INC", "RETRO"]:
            with self.subTest(kind=kind), self.assertRaisesRegex(vibe.VibeError, "已停止新建"):
                vibe.new_doc(self.tmp, kind, "示例")
        self.assertEqual(vibe.scan(self.tmp), [])

    def test_new_unknown_type(self):
        with self.assertRaises(vibe.VibeError):
            vibe.new_doc(self.tmp, "FOO", "x")


class TraceStatusTest(Base):
    def test_trace_chain_and_gaps(self):
        self.prd()
        self.trd(tds=(("TD-001-01", "FR-001"),))
        self.ticket("TASK-001", status="Done", repos=("demo-backend",))
        self.write("docs/testing/TEST-001.md", fm(id="TEST-001", title="t", type="TEST", status="Draft", owner="qa",
                                                  refs=["PRD-001"], updated="2026-11-16")
                   + test_body(["| TC-001 | FR-001 | a | b | c | 通过 |"]))
        out = vibe.trace(self.tmp)
        row1 = next(l for l in out.splitlines() if l.startswith("| FR-001"))
        self.assertIn("TD-001-01", row1)
        self.assertIn("TASK-001", row1)
        self.assertIn("TC-001", row1)
        row2 = next(l for l in out.splitlines() if l.startswith("| FR-002"))
        self.assertIn("无设计", row2)
        self.assertIn("无用例", row2)

    def test_same_fr_number_in_two_prds_not_mixed(self):
        self.prd()
        self.write("docs/prd/PRD-002.md", fm(id="PRD-002", title="另一个", type="PRD", status="Draft", owner="p",
                                             updated="2026-11-16") + PRD_BODY.format(tbd=""))
        self.trd(tds=(("TD-001-01", "FR-001"), ("TD-001-02", "FR-002")))
        out = vibe.trace(self.tmp)
        section2 = out.split("PRD-002")[1]
        self.assertNotIn("TD-001-01", section2)

    def test_status_lists_open_tbd_and_review(self):
        self.prd(status="InReview", approvers=(), tbd="| TBD-001 | 超时怎么办 | 产品 | Open | |")
        out = vibe.status(self.tmp, brief=True)
        self.assertIn("TBD-001", out)
        self.assertIn("PRD-001", out)

    def test_status_empty_project(self):
        self.assertIn("write-prd", vibe.status(self.tmp, brief=True))


class DefaultWorkflowTest(Base):
    def test_approved_trd_is_ready_for_ticket_planning_without_qa(self):
        prd = vibe.new_doc(self.tmp, "PRD", "需求")
        trd = vibe.new_doc(self.tmp, "TRD", "方案", refs=["PRD-001"])
        trd_meta, _ = vibe.parse_front_matter(trd.read_text(encoding="utf-8"))
        self.assertEqual(trd_meta.get("version"), "1.0")
        for doc in (prd, trd):
            body = doc.read_text(encoding="utf-8")
            self.assertNotIn("track:", body)
            self.assertNotIn("待确认事项", body)
        self.assertNotIn("无用例", vibe.trace(self.tmp))
        self.assertTrue(any("FR" in issue for issue in vibe.gate(self.tmp, "PRD-001")))
        self.assertTrue(any("repos" in issue for issue in vibe.gate(self.tmp, "TRD-001")))

        prd_text = prd.read_text(encoding="utf-8").replace(
            "## 验收标准", "### FR-001 查询栏目\n\n## 验收标准\n\n#### AC-001（FR-001）返回栏目")
        trd_text = trd.read_text(encoding="utf-8").replace("repos: []", "repos: [demo-backend]").replace(
            "## 详细设计", "## 详细设计\n\n### TD-001-01 查询接口\n\n关联需求 FR-001")
        prd.write_text(prd_text, encoding="utf-8")
        trd.write_text(trd_text, encoding="utf-8")
        self.assertFalse(vibe.gate(self.tmp, "PRD-001"))
        self.assertTrue(any("PRD-001" in issue for issue in vibe.gate(self.tmp, "TRD-001")))

        prd.write_text(prd_text.replace("Draft", "Approved").replace("approvers: []", "approvers: [产品]"),
                       encoding="utf-8")
        trd.write_text(trd_text.replace("关联需求 FR-001", ""), encoding="utf-8")
        self.assertTrue(any("FR-001" in issue for issue in vibe.gate(self.tmp, "TRD-001")))
        trd.write_text(trd_text, encoding="utf-8")
        self.assertEqual(vibe.gate(self.tmp, "TRD-001"), [])
        self.assertTrue(vibe.gate(self.tmp, "TRD-001", ready=True))

        approved = trd_text.replace("Draft", "Approved").replace("approvers: []", "approvers: [技术]")
        trd.write_text(approved, encoding="utf-8")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp),
                                 "gate", "TRD-001", "--ready"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("已批准，可以进入下一阶段", result.stdout)
        self.assertEqual(vibe.lint(self.tmp), [])
        self.assertIn("TD-001-01", vibe.trace(self.tmp))
        self.assertIn("无任务", vibe.trace(self.tmp))

        trd.write_text(approved.replace("demo-backend", "missing"), encoding="utf-8")
        self.assertTrue(any("missing" in issue for issue in vibe.gate(self.tmp, "TRD-001", ready=True)))

        prd.write_text(prd_text, encoding="utf-8")
        trd.write_text(approved, encoding="utf-8")
        self.assertTrue(any("PRD-001" in issue for issue in vibe.gate(self.tmp, "TRD-001", ready=True)))


class TicketWorkflowTest(Base):
    """使用公共门禁和清单验证跨仓库任务、覆盖范围和依赖。"""

    def setUp(self):
        super().setUp()
        self.prd()
        trd = self.trd(status="Approved", approvers=("技术",))
        self.trd_path = trd
        text = trd.read_text(encoding="utf-8").replace("refs: [PRD-001]", "refs: [PRD-001]\nrepos: [demo-backend, demo-frontend]")
        trd.write_text(text, encoding="utf-8")

    def task_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/vibe.py"), "--root",
                               str(self.tmp), *args], capture_output=True, text=True)

    def test_new_tasks_share_the_trd_document(self):
        for title in ("返回栏目", "访问推荐"):
            result = self.task_cli("new", "TASK", "--title", title, "--refs", "TRD-001")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("tasks/TRD-001-tasks.md", result.stdout)
        self.assertEqual([path.name for path in (self.tmp / "tasks").glob("*.md")], ["TRD-001-tasks.md"])
        tasks = [doc for doc in vibe.scan(self.tmp) if doc.type == "TASK"]
        self.assertEqual([(task.id, task.meta["title"], task.refs) for task in tasks], [
            ("TASK-001", "返回栏目", ["TRD-001"]), ("TASK-002", "访问推荐", ["TRD-001"]),
        ])

    def test_concurrent_task_creation_keeps_each_entry_and_id(self):
        titles = [f"验证栏目行为 {number}" for number in range(6)]

        def create(title):
            return self.task_cli("new", "TASK", "--title", title, "--refs", "TRD-001")

        with ThreadPoolExecutor(max_workers=len(titles)) as workers:
            for result in workers.map(create, titles):
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        tasks = [doc for doc in vibe.scan(self.tmp) if doc.type == "TASK"]
        self.assertCountEqual([task.meta["title"] for task in tasks], titles)
        self.assertEqual([task.id for task in tasks], [f"TASK-{number:03d}" for number in range(1, 7)])

    def test_resume_updates_one_task_and_retries_final_verification(self):
        self.ticket("TASK-001")
        self.ticket("TASK-002", covers=("TD-001-02",))
        # 本用例继续验证原有恢复流程，新格式使用Markdown及实际存在的Python静态夹具。
        from acceptance_markdown import acceptance_document, markdown_body, write_python_assets
        path = self.tmp / "tasks/TRD-001-tasks.md"
        text = path.read_text(encoding="utf-8").replace(
            "type: TASK", "type: TASK\ntask_schema: 3\ntask_kind: implementation")
        for ident in ("TASK-001", "TASK-002"):
            write_python_assets(self.tmp, ident)
        entries = vibe.task_entries(path, text)
        for entry in reversed(entries):
            body = markdown_body(acceptance_document(entry.id))
            value = entry.text.replace(TASK_BODY, body)
            start, end = entry.task_span
            text = text[:start] + value + text[end:]
        path.write_text(text, encoding="utf-8")
        early_finish = self.task_cli("task-finish", "TRD-001", "--status", "Passed", "--result", "全量通过")
        self.assertNotEqual(early_finish.returncode, 0, early_finish.stdout + early_finish.stderr)

        def update(*args):
            result = self.task_cli("task-update", *args)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        update("TASK-002", "--status", "Doing")
        result = self.task_cli("tickets", "TRD-001")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task_rows = [line for line in result.stdout.splitlines() if line.startswith("TASK-")]
        self.assertIn("TASK-002 Doing", task_rows[0])
        self.assertIn("TASK-001 Todo", task_rows[1])
        update("TASK-002", "--status", "Blocked", "--result", "单测失败")
        tasks = vibe.index(vibe.scan(self.tmp))
        self.assertEqual(tasks["TASK-001"].status, "Todo")
        self.assertEqual(tasks["TASK-002"].status, "Blocked")
        self.assertEqual(tasks["TASK-002"].meta["result"], "单测失败")
        update("TASK-002", "--status", "Todo")
        update("TASK-001", "--status", "Doing", "--commit", "demo-backend=" + "a" * 40)
        partial = self.task_cli("task-update", "TASK-001", "--status", "Done", "--result", "单测和评审通过")
        self.assertNotEqual(partial.returncode, 0, partial.stdout + partial.stderr)
        self.assertEqual(vibe.index(vibe.scan(self.tmp))["TASK-001"].status, "Doing")
        for task_id in ("TASK-001", "TASK-002"):
            update(task_id, "--status", "Doing")
            update(task_id, "--status", "Done", "--result", "单测和评审通过",
                   "--commit", "demo-backend=" + "a" * 40, "--commit", "demo-frontend=" + "b" * 40)
        for status, message in (("Failed", "集成测试失败"), ("Passed", "全部测试通过")):
            result = self.task_cli("task-finish", "TRD-001", "--status", status, "--result", message)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            text = (self.tmp / "tasks/TRD-001-tasks.md").read_text(encoding="utf-8")
            meta, _ = vibe.parse_front_matter(text)
            self.assertEqual(meta["verification"], status)
            self.assertEqual(meta["verification_result"], message)
        tasks = [doc for doc in vibe.scan(self.tmp) if doc.type == "TASK"]
        self.assertEqual([doc.status for doc in tasks], ["Done", "Done"])
        self.assertEqual(tasks[0].meta["commits"], ["demo-backend=" + "a" * 40, "demo-frontend=" + "b" * 40])

    def test_ticket_list_schedules_ready_tasks_and_checks_coverage(self):
        self.ticket("TASK-001", blockers=("TASK-003",))
        self.ticket("TASK-003", covers=("TD-001-02",))
        result = subprocess.run([sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp),
                                 "tickets", "TRD-001"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("TASK-003", result.stdout.splitlines()[0])
        self.assertTrue(any("TASK-003" in issue for issue in vibe.gate(self.tmp, "TASK-001", ready=True)))
        self.assertEqual(vibe.gate(self.tmp, "TASK-003", ready=True), [])
        self.ticket("TASK-003", status="Done", covers=("TD-001-02",))
        self.assertEqual(vibe.gate(self.tmp, "TASK-001", ready=True), [])
        self.ticket("TASK-003")
        self.assertTrue(any("TD-001-02" in issue for issue in vibe.gate(self.tmp, "TASK-001", ready=True)))

    def test_ready_tasks_follow_document_order(self):
        self.ticket("TASK-002", covers=("TD-001-02",))
        path = self.ticket("TASK-001")
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\n```markdown\n## TASK-099：验收示例中的标题\n```\n")
        result = self.task_cli("tickets", "TRD-001")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rows = [line.split()[0] for line in result.stdout.splitlines() if line.startswith("TASK-")]
        self.assertEqual(rows, ["TASK-002", "TASK-001"])
        self.assertIn("整体验证 Pending", result.stdout)

    def test_duplicate_task_id_across_trd_documents_blocks_execution(self):
        task_path = self.ticket("TASK-001", covers=("TD-001-01", "TD-001-02"))
        trd_text = self.trd_path.read_text(encoding="utf-8")
        self.write("docs/trd/TRD-002.md", trd_text.replace("TRD-001", "TRD-002").replace("TD-001-", "TD-002-"))
        task_text = task_path.read_text(encoding="utf-8")
        self.write("tasks/TRD-002-tasks.md", task_text.replace("TRD-001", "TRD-002").replace("TD-001-", "TD-002-"))

        commands = [
            ("tickets", "TRD-001"), ("tickets", "TRD-002"), ("gate", "TASK-001", "--ready"),
            ("task-update", "TASK-001", "--status", "Doing"),
        ]
        for command in commands:
            with self.subTest(command=command):
                result = self.task_cli(*command)
                output = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0, output)
                self.assertIn("TASK-001", output)
                self.assertIn("重复", output)
        tasks = [doc for doc in vibe.scan(self.tmp) if doc.type == "TASK"]
        self.assertEqual([doc.status for doc in tasks], ["Todo", "Todo"])

    def test_invalid_dependencies_design_and_repository_are_reported(self):
        self.ticket("TASK-001", blockers=("TASK-002", "TASK-009"), repos=("other",), covers=("TD-002-01",))
        self.ticket("TASK-002", blockers=("TASK-001",))
        issues = "\n".join(vibe.lint(self.tmp))
        for expected in ("other", "TD-002-01", "TASK-009", "循环"):
            self.assertIn(expected, issues)

    def test_draft_trd_and_blocked_tasks_cannot_start(self):
        self.ticket("TASK-001", status="Blocked", covers=("TD-001-01", "TD-001-02"))
        self.assertTrue(any("Blocked" in issue for issue in vibe.gate(self.tmp, "TASK-001", ready=True)))
        text = self.trd_path.read_text(encoding="utf-8")
        self.trd_path.write_text(text.replace("Approved", "Draft"), encoding="utf-8")
        self.assertTrue(any("TRD-001" in issue for issue in vibe.gate(self.tmp, "TASK-001", ready=True)))

    def test_ticket_listing_is_read_only_and_independent_tasks_can_continue(self):
        cmd = [sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp), "tickets", "TRD-001"]
        empty = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(empty.returncode, 1)
        self.assertIn("尚无任务卡", empty.stdout)
        self.assertEqual(list(self.tmp.glob("tasks/*.md")), [])

        template = vibe.new_doc(self.tmp, "TASK", "查询栏目", refs=["TRD-001"])
        self.assertIn("blocked_by: []", template.read_text(encoding="utf-8"))
        self.assertTrue(vibe.gate(self.tmp, "TASK-001", ready=True))
        self.ticket("TASK-001", status="Blocked")
        self.ticket("TASK-002", blockers=("TASK-001",))
        self.ticket("TASK-003", covers=("TD-001-02",))
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("TASK-003 Todo 可开工", result.stdout.splitlines()[0])
        self.assertIn("TASK-002 Todo 等待 TASK-001", result.stdout)


GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


def isolate_git(case):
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


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


@unittest.skipUnless(shutil.which("git"), "需要 git")
class ReposTest(Base):
    def setUp(self):
        super().setUp()
        isolate_git(self)
        self.remotes = Path(tempfile.mkdtemp())
        self.urls = {k: self.make_remote(k) for k in ("leave-server", "leave-web", "leave-qa")}
        self.write("config/project.yaml", "project: demo\ntopology: nested\n")
        self.write("config/repositories.yaml",
                   "# 注释\nrepositories:\n"
                   f"  leave-server:\n    url: {self.urls['leave-server']}   # 后端\n    default_branch: main\n    local_path: repos/leave-server\n"
                   f"  leave-web:\n    url: {self.urls['leave-web']}\n    default_branch: main\n"
                   f"  leave-qa:\n    url: {self.urls['leave-qa']}\n    optional: true\n")

    def tearDown(self):
        shutil.rmtree(self.remotes)
        super().tearDown()

    def make_remote(self, key):
        bare = self.remotes / f"{key}.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
        work = self.remotes / f"{key}-seed"
        subprocess.run(["git", "clone", "-q", str(bare), str(work)], check=True, capture_output=True)
        self.commit(work, "a.txt", "v1")
        return str(bare)

    def commit(self, work, name, text, push=True):
        (Path(work) / name).write_text(text, encoding="utf-8")
        git(work, "add", name)
        git(work, "commit", "-q", "-m", text)
        if push:
            git(work, "push", "-q", "origin", "HEAD:main")
        return git(work, "rev-parse", "HEAD")

    def test_load_repos_fields_and_default_path(self):
        repos = vibe.load_repos(self.tmp)
        self.assertEqual(list(repos), ["leave-server", "leave-web", "leave-qa"])
        self.assertEqual(repos["leave-server"]["url"], self.urls["leave-server"])
        self.assertEqual(repos["leave-qa"]["optional"], "true")
        paths = {k: p for k, _, p in vibe.repo_targets(self.tmp)}
        self.assertEqual(set(paths), {"leave-server", "leave-web"})
        self.assertEqual(paths["leave-web"], (self.tmp / "repos/leave-web").resolve())

    def test_sync_clones_then_fast_forwards_and_keeps_dirty(self):
        lines, ok = vibe.repos_sync(self.tmp)
        self.assertTrue(ok, lines)
        self.assertTrue((self.tmp / "repos/leave-server/a.txt").is_file())
        self.assertFalse((self.tmp / "repos/leave-qa").exists())
        new = self.commit(self.remotes / "leave-server-seed", "a.txt", "v2")
        (self.tmp / "repos/leave-web/a.txt").write_text("本地改动", encoding="utf-8")
        lines, ok = vibe.repos_sync(self.tmp)
        self.assertEqual(git(self.tmp / "repos/leave-server", "rev-parse", "HEAD"), new)
        self.assertIn("未提交改动", "\n".join(lines))
        self.assertEqual((self.tmp / "repos/leave-web/a.txt").read_text(encoding="utf-8"), "本地改动")
        lines, ok = vibe.repos_sync(self.tmp, include_optional=True)
        self.assertTrue((self.tmp / "repos/leave-qa/a.txt").is_file())

    def test_sync_unknown_key_and_monorepo(self):
        with self.assertRaises(vibe.VibeError):
            vibe.repos_sync(self.tmp, ["nope"])
        self.write("config/project.yaml", "project: demo\ntopology: monorepo\n")
        with self.assertRaises(vibe.VibeError):
            vibe.repos_sync(self.tmp)

    def test_status_table(self):
        vibe.repos_sync(self.tmp, ["leave-server"])
        out = vibe.repos_status(self.tmp)
        self.assertIn("| leave-server | repos/leave-server | main |", out)
        self.assertIn("| leave-web | repos/leave-web | 未克隆 |", out)
        self.assertIn("领先 0 / 落后 0", out)

    def test_lock_requires_clean_and_pushed(self):
        vibe.repos_sync(self.tmp)
        (self.tmp / "repos/leave-server/a.txt").write_text("脏", encoding="utf-8")
        with self.assertRaisesRegex(vibe.VibeError, "未提交改动"):
            vibe.repos_lock(self.tmp)
        git(self.tmp / "repos/leave-server", "checkout", "-q", "--", "a.txt")
        self.commit(self.tmp / "repos/leave-server", "b.txt", "local", push=False)
        with self.assertRaisesRegex(vibe.VibeError, "尚未推送"):
            vibe.repos_lock(self.tmp)

    def test_lock_then_checkout_restores_versions(self):
        vibe.repos_sync(self.tmp)
        sha = git(self.tmp / "repos/leave-server", "rev-parse", "HEAD")
        lock = vibe.repos_lock(self.tmp, "REL-001")
        text = lock.read_text(encoding="utf-8")
        self.assertIn(f"leave-server: {sha}", text)
        self.assertIn("release: REL-001", text)
        self.assertNotIn("leave-qa:", text)
        self.commit(self.remotes / "leave-server-seed", "a.txt", "v2")
        vibe.repos_sync(self.tmp)
        self.assertNotEqual(git(self.tmp / "repos/leave-server", "rev-parse", "HEAD"), sha)
        lines, ok = vibe.repos_checkout(self.tmp)
        self.assertTrue(ok, lines)
        self.assertEqual(git(self.tmp / "repos/leave-server", "rev-parse", "HEAD"), sha)

    def test_lint_repos(self):
        self.assertEqual(vibe.lint_repos(self.tmp), [])
        self.write("config/project.yaml", "project: demo\ntopology: weird\n")
        self.assertIn("topology", vibe.lint_repos(self.tmp)[0])
        self.write("config/project.yaml", "project: demo\ntopology: nested\n")
        self.write("config/repositories.yaml", "repositories:\n  leave-server:\n    local_path: ../leave-server\n")
        self.assertIn("repos/leave-server", vibe.lint_repos(self.tmp)[0])
        self.write("config/repositories.yaml", "repositories:\n  backend:\n    url: git@github.com:org/leave-server.git\n")
        self.assertIn("仓库名 leave-server", vibe.lint_repos(self.tmp)[0])
        self.write("config/repositories.yaml", "repositories:\n  leave-server:\n    url: https://github.com/org/leave-server\n")
        self.assertEqual(vibe.lint_repos(self.tmp), [])
        self.write("config/repositories.yaml", "repositories:\n  leave-server:\n    url: git@github.com:org/leave-server.git\n")
        git(self.tmp, "init", "-q")
        self.assertTrue(any(".gitignore" in i for i in vibe.lint_repos(self.tmp)))
        self.write(".gitignore", "/repos/*\n!/repos/README.md\n")
        self.write("repos/README.md", "说明")
        self.assertEqual(vibe.lint_repos(self.tmp), [])
        self.write("repos/leave-server.txt", "误提交")
        git(self.tmp, "add", "-f", "repos/leave-server.txt")
        self.assertTrue(any("误跟踪" in i for i in vibe.lint_repos(self.tmp)))


class CliTest(Base):
    def test_cli_outside_project_gives_clean_error(self):
        with tempfile.TemporaryDirectory() as d:
            code = vibe.main(["--root", d, "lint"])
        self.assertEqual(code, 1)

    def test_cli_lint_ok(self):
        self.assertEqual(vibe.main(["--root", str(self.tmp), "lint"]), 0)


sys.path.insert(0, str(ROOT / "tests"))
import test_framework as _tf  # noqa: E402


class FrameworkCliTest(_tf.SourceBase):
    def setUp(self):
        super().setUp()
        self.release("1.0.0", {"framework.yaml": "version: 1.0.0\nowned:\n  - tools/**\n", "tools/a.txt": "a\n"})
        self.release("1.1.0", {"framework.yaml": "version: 1.1.0\nowned:\n  - tools/**\n", "tools/a.txt": "a2\n"})

    def run_cli(self, *argv):
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = vibe.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_status_without_lock_fails_with_hint(self):
        code, _, err = self.run_cli("--root", str(self.proj), "framework", "status")
        self.assertEqual(code, 1)
        self.assertIn("framework adopt", err)

    def test_init_works_without_project_yaml(self):
        code, out, _ = self.run_cli("--root", str(self.proj), "framework", "init",
                                    "--source", str(self.src), "--version", "1.0.0")
        self.assertEqual(code, 0)
        self.assertTrue((self.proj / "tools" / "a.txt").is_file())
        code, out, _ = self.run_cli("--root", str(self.proj), "framework", "status")
        self.assertEqual(code, 0)
        self.assertIn("1.0.0", out)

    def test_adopt_requires_source_without_lock(self):
        code, _, err = self.run_cli("--root", str(self.proj), "framework", "adopt", "--version", "1.0.0")
        self.assertEqual(code, 1)
        self.assertIn("--source", err)

    def test_upgrade_dry_run_and_apply(self):
        self.init_project("1.0.0")
        code, out, _ = self.run_cli("--root", str(self.proj), "framework", "upgrade", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("1.1.0", out)
        self.assertEqual((self.proj / "tools" / "a.txt").read_text(), "a\n")
        code, _, _ = self.run_cli("--root", str(self.proj), "framework", "upgrade", "--to", "1.1.0")
        self.assertEqual(code, 0)
        self.assertEqual((self.proj / "tools" / "a.txt").read_text(), "a2\n")

    def test_adopt_uses_lock_source_by_default(self):
        self.init_project("1.0.0")
        code, _, _ = self.run_cli("--root", str(self.proj), "framework", "adopt", "--version", "1.1.0")
        self.assertEqual(code, 0)
        self.assertIn("1.1.0", (self.proj / ".vibe" / "framework.lock").read_text())


if __name__ == "__main__":
    unittest.main()
