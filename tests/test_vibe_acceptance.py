"""任务验收门禁回归：只使用临时工作区，不需要数据库或容器。"""
import copy
import json
import subprocess
import sys

from test_vibe import Base, ROOT, vibe


def acceptance_record(repos=("demo-backend", "demo-frontend")):
    """生成完整证据，版本使用固定测试值，不声称对应实际业务仓库。"""
    versions = {repo: char * 40 for repo, char in zip(repos, "ab")}
    return {
        "plans": [{"id": "AC-01", "method": "integration", "entry": "PermissionIT#revoke",
                   "command": "mvn verify", "data": "UserFixture", "cleanup": "销毁隔离数据库",
                   "environment": "隔离 MySQL，身份服务替身", "baseline": "B1"}],
        "baselines": [{"id": "B1", "kind": "existing", "repo": repos[0], "commit": "c" * 40,
                       "first_result": "Passed", "report": "reports/baseline.txt"}],
        "runs": [{"id": "R1", "directory": "repos/demo-backend", "command": "mvn verify",
                  "executed_at": "2026-12-03T10:00:00+08:00", "versions": versions,
                  "result": "Passed", "report": "reports/verify.xml"}],
        "results": [{"id": "AC-01", "status": "Passed", "run": "R1"}],
        "delivery_versions": dict(versions), "test_changes": "原基线测试未修改，已评审核对"
    }


class AcceptanceWorkflowTest(Base):
    """经过真实 CLI 检查数据契约、状态分离和历史兼容。"""

    def setUp(self):
        super().setUp()
        self.prd()
        path = self.trd(status="Approved", approvers=("技术",))
        path.write_text(path.read_text().replace("refs: [PRD-001]", "refs: [PRD-001]\nrepos: [demo-backend, demo-frontend]"))
        self.record = acceptance_record()
        self.save()

    def save(self, *, record=None, schema="2", status="Doing", kind="implementation", checklist=None):
        payload = self.record if record is None else record
        path = self.ticket("TASK-001", status=status, covers=("TD-001-01", "TD-001-02"))
        original = self.task_sections["TASK-001"]
        text = original
        text = text.replace("status: " + status, f"status: {status}\ntask_schema: {schema}\ntask_kind: {kind}")
        text = text.replace("- [ ] 可查询栏目", checklist or "- [ ] AC-01 用户拥有权限时查询成功，撤权后返回403")
        text += "\n### 验收记录\n\n```json acceptance\n" + json.dumps(payload, ensure_ascii=False, indent=2) + "\n```\n"
        path.write_text(path.read_text().replace(original, text))
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp), *args],
                              capture_output=True, text=True)

    def check(self, phase="delivery", success=True, contains=""):
        result = self.cli("task-check", "TASK-001", "--phase", phase)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode == 0, success, output)
        self.assertIn(contains, output)
        return output

    def done(self):
        return self.cli("task-update", "TASK-001", "--status", "Done", "--result", "实现评审完成",
                        "--commit", "demo-backend=" + "a" * 40, "--commit", "demo-frontend=" + "b" * 40)

    def test_plan_does_not_require_baseline_or_runs_yet(self):
        self.record.update(baselines=[], runs=[], results=[], delivery_versions={}, test_changes="")
        self.record["plans"][0]["baseline"] = ""
        self.save()
        self.check("plan")
        self.check("baseline", success=False, contains="基线")

    def test_plan_requires_data_cleanup_and_unique_acceptance_mapping(self):
        for field in ("data", "cleanup", "environment", "entry", "command"):
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                record["plans"][0][field] = ""
                self.save(record=record)
                self.check("plan", success=False, contains=field)
        self.save(checklist="- [ ] AC-01 场景一\n- [ ] AC-01 场景二")
        self.check("plan", success=False, contains="重复")
        self.record["plans"][0]["id"] = "AC-99"
        self.save()
        self.check("plan", success=False, contains="AC-01")

    def test_baseline_requires_commit_first_result_and_blocker_recovery(self):
        self.record["baselines"][0].pop("commit")
        self.save()
        self.check("baseline", success=False, contains="commit")
        baseline = self.record["baselines"][0]
        baseline.update(commit="c" * 40, first_result="Blocked", reason="容器socket权限不足")
        self.save()
        self.check("baseline", success=False, contains="recovery")
        baseline["recovery"] = "取得容器运行权限后执行原命令"
        self.save()
        self.check("baseline")

    def test_expected_failure_requires_behavior_reason(self):
        self.record["baselines"][0]["first_result"] = "ExpectedFailure"
        self.save()
        self.check("baseline", success=False, contains="reason")
        self.record["baselines"][0]["reason"] = "预期403，实际200"
        self.save()
        self.check("baseline")

    def test_complete_evidence_and_independent_baseline_commit(self):
        self.check()
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.assertEqual(task.status, "Done")
        self.assertEqual(task.meta["acceptance_status"], "Passed")
        self.assertNotIn("demo-backend=" + "c" * 40, task.meta["commits"])

    def test_pending_failed_or_missing_evidence_cannot_complete_implementation(self):
        for status in ("Pending", "Failed"):
            with self.subTest(status=status):
                record = copy.deepcopy(self.record)
                record["results"][0]["status"] = status
                record["runs"][0].update(result="Failed", reason="预期403，实际200")
                self.save(record=record)
                self.assertNotEqual(self.done().returncode, 0)
        self.record["runs"][0]["report"] = ""
        self.save()
        self.check(success=False, contains="report")

    def test_blocked_acceptance_allows_delivery_and_resumption_after_done(self):
        self.record["results"][0]["status"] = "Blocked"
        self.record["runs"][0].update(result="Blocked", reason="第三方尚未提供租户", recovery="提供测试租户后补跑")
        self.save()
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(vibe.index(vibe.scan(self.tmp))["TASK-001"].meta["acceptance_status"], "Blocked")
        result = self.cli("task-finish", "TRD-001", "--status", "Passed", "--result", "全量通过")
        self.assertNotEqual(result.returncode, 0)
        result = self.cli("task-finish", "TRD-001", "--status", "Blocked", "--result", "等待租户")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.record["results"][0]["status"] = "Passed"
        self.record["runs"][0]["result"] = "Passed"
        self.save(status="Done")
        result = self.cli("task-acceptance", "TASK-001", "--result", "租户可用，补跑通过")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.assertEqual(task.status, "Done")
        self.assertEqual(task.meta["acceptance_status"], "Passed")
        result = self.cli("task-finish", "TRD-001", "--status", "Passed", "--result", "全量通过")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_stale_version_result_mismatch_and_missing_review_rejected(self):
        records = []
        record = copy.deepcopy(self.record)
        record["delivery_versions"]["demo-backend"] = "e" * 40
        records.append((record, "版本"))
        record = copy.deepcopy(self.record)
        record["runs"][0]["result"] = "Blocked"
        record["runs"][0].update(reason="无权限", recovery="授权后执行")
        records.append((record, "不一致"))
        record = copy.deepcopy(self.record)
        record["test_changes"] = ""
        records.append((record, "test_changes"))
        for record, expected in records:
            with self.subTest(expected=expected):
                self.save(record=record)
                self.check(success=False, contains=expected)

    def test_shared_run_partial_results_and_blocked_recovery(self):
        plan = copy.deepcopy(self.record["plans"][0])
        plan["id"] = "AC-02"
        self.record["plans"].append(plan)
        self.record["results"].append({"id": "AC-02", "status": "Blocked", "run": "R2"})
        run = copy.deepcopy(self.record["runs"][0])
        run.update(id="R2", result="Blocked", reason="第三方服务未就绪", recovery="服务就绪后执行")
        self.record["runs"].append(run)
        self.save(checklist="- [ ] AC-01 查询成功\n- [ ] AC-02 真实身份联调成功")
        self.check()
        output = self.done()
        self.assertEqual(output.returncode, 0, output.stdout + output.stderr)
        self.assertEqual(vibe.index(vibe.scan(self.tmp))["TASK-001"].meta["acceptance_status"], "Partial")

    def test_manual_verification_task_needs_no_business_commit(self):
        self.record["plans"][0]["method"] = "manual"
        self.record["baselines"][0] = {"id": "B1", "kind": "manual", "repo": "demo-backend",
             "reference": "tasks/TRD-001-tasks.md#AC-01", "first_result": "Blocked", "report": "reports/preflight.txt",
             "reason": "等待测试租户", "recovery": "取得租户后执行固定步骤"}
        self.save(kind="verification")
        result = self.cli("task-update", "TASK-001", "--status", "Done", "--result", "人工验证完成")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_legacy_done_readable_but_unfinished_requires_upgrade_only_when_resumed(self):
        path = self.ticket("TASK-001", status="Done", covers=("TD-001-01", "TD-001-02"))
        self.assertEqual(self.cli("tickets", "TRD-001").returncode, 0)
        self.ticket("TASK-001", status="Todo", covers=("TD-001-01", "TD-001-02"))
        result = self.cli("task-update", "TASK-001", "--status", "Doing")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("task_schema", result.stdout + result.stderr)

    def test_malformed_or_duplicate_record_is_reported_without_traceback(self):
        for value in ([], {"plans": "wrong"}, {"plans": [None]}):
            self.save(record=value)
            output = self.check("plan", success=False)
            self.assertNotIn("Traceback", output)
        path = self.save()
        path.write_text(path.read_text() + "\n```json acceptance\n{}\n```\n")
        self.check("plan", success=False, contains="唯一")

    def test_document_commands_are_never_executed(self):
        marker = self.tmp / "should-not-exist"
        self.record["plans"][0]["command"] = f"touch {marker}"
        self.save()
        self.check("plan")
        self.assertFalse(marker.exists())

    def test_new_baseline_cannot_be_the_final_business_commit(self):
        self.record["baselines"][0].update(kind="new", commit="a" * 40)
        self.save()
        result = self.done()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("单独提交", result.stdout + result.stderr)

    def test_invalid_types_dates_and_private_reports_are_rejected_cleanly(self):
        changes = [
            ("plans", "method", []), ("plans", "baseline", {}),
            ("baselines", "commit", {}), ("runs", "versions", []),
            ("runs", "executed_at", "2026-12-03T10:00:00"),
            ("runs", "report", "/Users/private/report.xml"),
            ("results", "run", []), ("results", "status", "Ignored"),
        ]
        for section, field, value in changes:
            with self.subTest(section=section, field=field):
                record = copy.deepcopy(self.record)
                record[section][0][field] = value
                self.save(record=record)
                output = self.check(success=False)
                self.assertNotIn("Traceback", output)

    def test_legacy_done_does_not_block_new_task_and_schema_cannot_be_unknown(self):
        self.ticket("TASK-002", status="Done", covers=("TD-001-02",))
        self.save()
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.save(schema="99")
        self.check("plan", success=False, contains="task_schema")

    def test_done_acceptance_can_record_failure_and_invalidates_overall_pass(self):
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.cli("task-finish", "TRD-001", "--status", "Passed", "--result", "全量通过")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = self.tmp / "tasks/TRD-001-tasks.md"
        original = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        text = path.read_text()
        self.record["results"][0]["status"] = "Failed"
        self.record["runs"][0].update(result="Failed", reason="实际请求返回200，预期403")
        from vibe_acceptance import BLOCK
        text = BLOCK.sub(lambda _: "```json acceptance\n" + json.dumps(self.record) + "\n```", text)
        path.write_text(text)
        result = self.cli("task-acceptance", "TASK-001", "--result", "补验发现回归，需修复任务")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        meta, _ = vibe.parse_front_matter(path.read_text())
        self.assertEqual((task.status, task.meta["acceptance_status"]), ("Done", "Failed"))
        self.assertEqual(task.meta["commits"], original.meta["commits"])
        self.assertEqual(task.meta["result"], original.meta["result"])
        self.assertEqual(meta["verification"], "Pending")

    def test_shared_passed_run_and_multiple_criteria(self):
        plan = copy.deepcopy(self.record["plans"][0])
        plan["id"] = "AC-02"
        self.record["plans"].append(plan)
        self.record["results"].append({"id": "AC-02", "status": "Passed", "run": "R1"})
        self.save(checklist="- [ ] AC-01 有权限时成功\n- [ ] AC-02 撤权后拒绝")
        self.check()

    def test_late_test_changes_require_new_evidence_and_checked_status_syncs(self):
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = self.tmp / "tasks/TRD-001-tasks.md"
        self.assertIn("- [x] AC-01", path.read_text())
        from vibe_acceptance import BLOCK
        self.record["results"][0]["status"] = "Blocked"
        self.record["runs"][0].update(result="Blocked", reason="权限不足", recovery="修复权限后补跑")
        path.write_text(BLOCK.sub(lambda _: "```json acceptance\n" + json.dumps(self.record) + "\n```", path.read_text()))
        result = self.cli("task-acceptance", "TASK-001", "--result", "验收受阻")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("- [ ] AC-01", path.read_text())

    def test_checked_blocked_item_rejected_by_delivery_but_supplement_can_sync(self):
        self.record["results"][0]["status"] = "Blocked"
        self.record["runs"][0].update(result="Blocked", reason="无容器权限", recovery="取得权限后补跑")
        self.save(checklist="- [x] AC-01 撤权后拒绝")
        self.check(success=False, contains="勾选")
        result = self.cli("task-acceptance", "TASK-001", "--result", "更正受阻验收勾选")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.check()

    def test_two_file_framework_bootstrap_does_not_require_acceptance_module(self):
        import shutil
        directory = self.tmp / "bootstrap"
        directory.mkdir()
        for filename in ("vibe.py", "vibe_framework.py"):
            shutil.copyfile(ROOT / "scripts" / filename, directory / filename)
        result = subprocess.run([sys.executable, str(directory / "vibe.py"), "framework", "init"],
                                cwd=directory, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("init 需要 --source", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        result = subprocess.run([sys.executable, str(directory / "vibe.py"), "lint"],
                                cwd=directory, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("vibe_acceptance.py", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
