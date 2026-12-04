"""Markdown验收门禁回归：验证准备、交付、历史兼容与静态检查边界。"""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from acceptance_markdown import acceptance_document, markdown_body, write_python_assets
from test_vibe import Base, ROOT, fm, vibe


def legacy_record():
    """旧schema2历史记录仍可读取，但新流程不再要求测试基线。"""
    return {
        "plans": [{"id": "AC-01", "method": "integration", "entry": "PermissionIT#revoke",
                   "command": "mvn verify", "data": "UserFixture", "cleanup": "清理隔离库", "environment": "隔离MySQL"}],
        "runs": [{"id": "R1", "directory": "repos/demo-backend", "command": "mvn verify",
                  "executed_at": "2026-12-03T10:00:00+08:00", "versions": {"demo-backend": "a" * 40, "demo-frontend": "b" * 40},
                  "result": "Passed", "report": "reports/verify.xml"}],
        "results": [{"id": "AC-01", "status": "Passed", "run": "R1"}],
        "delivery_versions": {"demo-backend": "a" * 40, "demo-frontend": "b" * 40}, "test_changes": "测试无变化，已评审核对"
    }


class AcceptanceWorkflowTest(Base):
    """经过真实CLI验证任务阶段及记录，绝不执行所引用的验收脚本。"""

    def setUp(self):
        super().setUp()
        self.prd()
        trd = self.trd(status="Approved", approvers=("技术",))
        trd.write_text(trd.read_text().replace("refs: [PRD-001]", "refs: [PRD-001]\nrepos: [demo-backend, demo-frontend]"))
        self.record = acceptance_document()
        self.save()
        write_python_assets(self.tmp)

    def save(self, *, record=None, schema="3", status="Doing", kind="implementation"):
        payload = self.record if record is None else record
        entry = "## TASK-001：撤权即时生效\n\n" + fm(
            id="TASK-001", title="撤权即时生效", type="TASK", status=status, task_schema=schema, task_kind=kind,
            owner="orchestrator", repos=["demo-backend", "demo-frontend"], covers=["TD-001-01", "TD-001-02"],
            blocked_by=[], updated="2026-12-03", commits=[], result='""') + "\n" + markdown_body(payload)
        return self.write("tasks/TRD-001-tasks.md", fm(verification="Pending", verification_result='""') + "\n# TRD-001 任务清单\n\n" + entry)

    def edit_record(self):
        """仅更新正文，保留CLI登记的实现状态、提交及结果。"""
        path = self.tmp / "tasks/TRD-001-tasks.md"
        doc = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        path.write_text(path.read_text().replace(doc.body, "\n" + markdown_body(self.record)))
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/vibe.py"), "--root", str(self.tmp), *args], capture_output=True, text=True)

    def check(self, phase="delivery", *, success=True, contains=""):
        result = self.cli("task-check", "TASK-001", "--phase", phase)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode == 0, success, output)
        self.assertIn(contains, output)
        self.assertNotIn("Traceback", output)
        return output

    def done(self):
        return self.cli("task-update", "TASK-001", "--status", "Done", "--result", "实现及评审完成",
                        "--commit", "demo-backend=" + "a" * 40, "--commit", "demo-frontend=" + "b" * 40)

    def test_markdown_plan_does_not_require_execution_or_test_baseline(self):
        self.record.update(runs=[], results=[], versions={}, changes="")
        self.save()
        self.check("plan")
        self.check("prepared")
        result = self.cli("task-check", "TASK-001", "--phase", "baseline")
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)

    def test_plan_requires_conditions_data_cleanup_and_unique_ids(self):
        for group, field in (("scenarios", "前置条件"), ("scenarios", "预期结果"), ("scenarios", "执行命令"),
                             ("data", "初始化入口"), ("data", "清理入口"), ("data", "隔离方式"), ("data", "初始化时机")):
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                (record[group][0] if group == "scenarios" else record[group])[field] = ""
                self.save(record=record)
                self.check("plan", success=False, contains=field)
        self.record["scenarios"].append(copy.deepcopy(self.record["scenarios"][0]))
        self.save()
        self.check("plan", success=False, contains="重复")

    def test_prepared_checks_actual_script_fixture_readiness_and_python_syntax(self):
        test = self.tmp / "acceptance/TASK-001/test_permission.py"
        fixture = self.tmp / "acceptance/TASK-001/fixtures.py"
        test.unlink()
        self.check("plan")
        self.check("prepared", success=False)
        result = self.cli("task-update", "TASK-001", "--status", "Doing")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        write_python_assets(self.tmp)
        fixture.write_text("def prepare(:\n")
        self.check("prepared", success=False)
        write_python_assets(self.tmp)
        self.record["data"]["就绪检查"] = "acceptance/TASK-001/fixtures.py#does_not_exist"
        self.save()
        self.check("prepared", success=False)

    def test_prepared_rejects_empty_placeholder_test_and_fixture(self):
        test = self.tmp / "acceptance/TASK-001/test_permission.py"
        fixture = self.tmp / "acceptance/TASK-001/fixtures.py"
        for body in ("pass", "...", "raise NotImplementedError('待实现')"):
            with self.subTest(body=body):
                write_python_assets(self.tmp)
                test.write_text("class PermissionAcceptance:\n    def test_revoked(self):\n        " + body + "\n")
                self.check("prepared", success=False)
        write_python_assets(self.tmp)
        fixture.write_text("def prepare(client):\n    pass\ndef cleanup(client, user):\n    pass\ndef wait_ready(client):\n    pass\n")
        self.check("prepared", success=False)

    def test_prepared_never_imports_scripts_or_executes_document_commands(self):
        marker = self.tmp / "unexpected-execution"
        script = self.tmp / "acceptance/TASK-001/test_permission.py"
        script.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n" + script.read_text())
        self.record["scenarios"][0]["执行命令"] = f"touch {marker}"
        self.save()
        self.check("prepared")
        self.assertFalse(marker.exists())

    def test_prepared_rejects_paths_outside_acceptance_and_symlinks(self):
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "test_permission.py"
            external.write_text((self.tmp / "acceptance/TASK-001/test_permission.py").read_text())
            for entry in (str(external) + "#PermissionAcceptance.test_revoked", "../test_permission.py#test_revoked",
                          "repos/demo-backend/src/test_permission.py#test_revoked"):
                with self.subTest(entry=entry):
                    self.record["scenarios"][0]["测试入口"] = entry
                    self.save()
                    self.check("prepared", success=False)
            self.record = acceptance_document()
            script = self.tmp / "acceptance/TASK-001/test_permission.py"
            script.unlink()
            script.symlink_to(external)
            self.save()
            self.check("prepared", success=False)

    def test_environment_blocker_requires_recovery_and_blocks_data_readiness(self):
        self.record["data"].update(准备状态="受阻", 受阻原因="容器权限不足")
        self.save()
        self.check("plan", success=False, contains="恢复条件")
        self.record["data"]["恢复条件"] = "取得测试容器访问权限后运行"
        self.save()
        self.check("plan")
        self.check("prepared", success=False, contains="测试数据尚未准备完成")

    def test_other_unprepared_task_does_not_block_current_task(self):
        record = acceptance_document("TASK-002")
        path = self.tmp / "tasks/TRD-001-tasks.md"
        text = "\n## TASK-002：其他未实现功能\n\n" + fm(
            id="TASK-002", title="其他功能", type="TASK", task_schema="3", task_kind="implementation", status="Todo",
            owner="orchestrator", repos=["demo-backend"], covers=["TD-001-01"], blocked_by=[], updated="2026-12-03", commits=[])
        path.write_text(path.read_text() + text + "\n" + markdown_body(record))
        result = self.cli("task-update", "TASK-001", "--status", "Doing")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.tmp / "acceptance/TASK-002").exists())

    def test_acceptance_dependency_blocks_until_pass_but_implementation_dependency_can_continue(self):
        self.record["results"][0]["结果"] = "受阻"
        self.record["runs"][0].update(结果="受阻", 原因="数据库不可达", 恢复条件="恢复测试数据库后补验")
        self.save()
        self.assertEqual(self.done().returncode, 0)
        path = self.tmp / "tasks/TRD-001-tasks.md"
        record = acceptance_document("TASK-002")
        text = "\n## TASK-002：消费前置结果\n\n" + fm(
            id="TASK-002", title="后续任务", type="TASK", task_schema="3", task_kind="implementation", status="Todo",
            owner="orchestrator", repos=["demo-backend"], covers=["TD-001-01"], blocked_by=["TASK-001"],
            acceptance_blocked_by=["TASK-001"], updated="2026-12-04", commits=[])
        path.write_text(path.read_text() + text + "\n" + markdown_body(record))
        self.assertNotEqual(self.cli("task-update", "TASK-002", "--status", "Doing").returncode, 0)
        self.assertIn("TASK-001 验收未通过", self.cli("tickets", "TRD-001").stdout)
        path.write_text(path.read_text().replace("acceptance_blocked_by: [TASK-001]", "acceptance_blocked_by: []"))
        result = self.cli("task-update", "TASK-002", "--status", "Doing")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path.write_text(path.read_text().replace("acceptance_blocked_by: []", "acceptance_blocked_by: [TASK-001]"))
        self.record["results"][0]["结果"] = "通过"
        self.record["runs"][0]["结果"] = "通过"
        self.edit_record()
        self.assertEqual(self.cli("task-acceptance", "TASK-001", "--result", "补验通过").returncode, 0)
        result = self.cli("task-update", "TASK-002", "--status", "Doing")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        self.record["runs"][0]["demo-backend"] = "f" * 40
        self.edit_record()
        result = self.cli("task-update", "TASK-002", "--status", "Doing")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("验收证据无效", result.stderr)

    def test_acceptance_dependencies_validate_reference_type_and_cycles(self):
        path = self.save()
        original = path.read_text()
        for value in ("TASK-999", "PRD-001", "TASK-001"):
            with self.subTest(dependency=value):
                path.write_text(original.replace("blocked_by: []", f"blocked_by: []\nacceptance_blocked_by: [{value}]"))
                self.assertNotEqual(self.cli("tickets", "TRD-001").returncode, 0)
        path.write_text(original.replace("blocked_by: []", "blocked_by: []\nacceptance_blocked_by: TASK-001"))
        result = self.cli("tickets", "TRD-001")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("acceptance_blocked_by 必须使用列表", result.stdout)

    def test_complete_markdown_evidence_delivers_without_separate_test_commit(self):
        self.check()
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.assertEqual((task.status, task.meta["acceptance_status"]), ("Done", "Passed"))
        self.assertNotIn("json acceptance", task.text)
        self.assertNotIn("baseline", task.text)

    def test_pending_failed_or_missing_reports_cannot_complete_implementation(self):
        for status in ("待执行", "失败"):
            record = copy.deepcopy(self.record)
            record["results"][0]["结果"] = status
            record["runs"][0].update(结果="失败", 原因="预期403，实际200")
            self.save(record=record)
            self.assertNotEqual(self.done().returncode, 0)
        self.record["runs"][0]["证据"] = ""
        self.save()
        self.check(success=False)

    def test_stale_script_or_business_version_and_result_mismatch_rejected(self):
        for group, key in (("versions", "workspace"), ("versions", "demo-backend"), ("runs", "脚本版本")):
            with self.subTest(group=group, key=key):
                record = copy.deepcopy(self.record)
                (record[group][0] if group == "runs" else record[group])[key] = "e" * 40
                self.save(record=record)
                self.check(success=False, contains="版本")
        self.record["runs"][0].update(结果="受阻", 原因="服务不可达", 恢复条件="恢复测试服务")
        self.save()
        self.check(success=False, contains="不一致")

    def test_invalid_dates_private_reports_and_unknown_result_rejected_cleanly(self):
        for group, key, value in (("runs", "执行时间", "2026-12-03T10:00:00"),
            ("runs", "证据", "/Users/private/report.txt"), ("results", "结果", "忽略")):
            record = copy.deepcopy(self.record)
            record[group][0][key] = value
            self.save(record=record)
            self.check(success=False)

    def test_blocked_acceptance_allows_handoff_and_done_supplement(self):
        self.record["results"][0]["结果"] = "受阻"
        self.record["runs"][0].update(结果="受阻", 原因="第三方尚未提供租户", 恢复条件="提供测试租户后补跑", 数据清理="未创建数据")
        self.save()
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.assertEqual(task.meta["acceptance_status"], "Blocked")
        self.assertNotEqual(self.cli("task-finish", "TRD-001", "--status", "Passed", "--result", "通过").returncode, 0)
        self.assertEqual(self.cli("task-finish", "TRD-001", "--status", "Blocked", "--result", "等待租户").returncode, 0)
        self.record["results"][0]["结果"] = "通过"
        self.record["runs"][0]["结果"] = "通过"
        self.edit_record()
        result = self.cli("task-acceptance", "TASK-001", "--result", "补验通过")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.assertEqual((task.status, task.meta["acceptance_status"]), ("Done", "Passed"))
        self.assertEqual(self.cli("task-finish", "TRD-001", "--status", "Passed", "--result", "全部通过").returncode, 0)

    def test_failed_supplement_keeps_implementation_and_invalidates_overall_pass(self):
        self.assertEqual(self.done().returncode, 0)
        self.assertEqual(self.cli("task-finish", "TRD-001", "--status", "Passed", "--result", "全部通过").returncode, 0)
        previous = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.record["results"][0]["结果"] = "失败"
        self.record["runs"][0].update(结果="失败", 原因="预期403实际200")
        self.edit_record()
        result = self.cli("task-acceptance", "TASK-001", "--result", "补验发现回归")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        task = vibe.index(vibe.scan(self.tmp))["TASK-001"]
        self.assertEqual((task.status, task.meta["acceptance_status"]), ("Done", "Failed"))
        self.assertEqual(task.meta["commits"], previous.meta["commits"])
        self.assertEqual(task.meta["result"], previous.meta["result"])
        meta, _ = vibe.parse_front_matter(task.path.read_text())
        self.assertEqual(meta["verification"], "Pending")

    def test_shared_run_partial_results_and_recovery(self):
        scenario = copy.deepcopy(self.record["scenarios"][0])
        scenario.update(id="AC-02", title="真实第三方联调", 验收方式="人工", 测试入口="浏览器固定操作步骤",
                        执行命令="人工执行登录跳转并核对me", 例外原因="真实租户登录需要人工浏览器交互")
        self.record["scenarios"].append(scenario)
        run = copy.deepcopy(self.record["runs"][0])
        run.update(id="RUN-02", 结果="受阻", 原因="无租户", 恢复条件="取得租户后补验")
        self.record["runs"].append(run)
        self.record["results"].append({"id": "AC-02", "结果": "受阻", "执行记录": "RUN-02"})
        self.save()
        self.assertEqual(self.done().returncode, 0)
        self.assertEqual(vibe.index(vibe.scan(self.tmp))["TASK-001"].meta["acceptance_status"], "Partial")
        self.record["results"][1].update(结果="通过", 执行记录="RUN-01")
        self.save()
        self.check()

    def test_manual_acceptance_needs_no_exception_or_business_commit(self):
        self.record["scenarios"][0].update(验收方式="人工", 测试入口="固定视觉检查步骤", 执行命令="人工检查亮暗主题")
        self.record["data"].update(初始化入口="人工创建测试账号", 清理入口="人工删除本次账号", 就绪检查="人工检查登录页可访问")
        self.record["unit"] = "不适用：纯人工验收，无业务代码修改"
        self.save(kind="verification")
        self.check("plan")
        shutil.rmtree(self.tmp / "acceptance")
        self.check("prepared")
        result = self.cli("task-update", "TASK-001", "--status", "Done", "--result", "人工验收完成")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_material_version_names_review_steps_without_claiming_a_script_exists(self):
        self.record["scenarios"][0].update(验收方式="代码评审", 测试入口="配置差异评审清单", 执行命令="逐项核对清单")
        self.record["data"] = {"数据内容": "不适用：配置评审无需数据库或服务"}
        self.record["runs"][0]["材料版本"] = self.record["runs"][0].pop("脚本版本")
        self.save(kind="verification")
        shutil.rmtree(self.tmp / "acceptance")
        self.check("delivery")

    def test_duplicate_fields_and_unknown_schema_report_without_traceback(self):
        path = self.save()
        path.write_text(path.read_text().replace("- 预期结果：", "- 操作：重复操作\n- 预期结果：", 1))
        self.check("plan", success=False, contains="重复")
        self.save(schema="99")
        self.check("plan", success=False, contains="task_schema")

    def test_schema2_done_keeps_history_readable_and_can_supplement_without_baseline(self):
        text = fm(id="TASK-001", title="历史任务", type="TASK", task_schema="2", task_kind="implementation", status="Done",
                  owner="orchestrator", repos=["demo-backend", "demo-frontend"], covers=["TD-001-01", "TD-001-02"],
                  blocked_by=[], updated="2026-12-03", commits=["demo-backend=" + "a" * 40, "demo-frontend=" + "b" * 40], result='"历史实现"')
        text += "\n### 交付行为\n\n历史行为。\n\n### 验收标准\n\n- [x] AC-01 历史标准\n\n### 验收记录\n\n```json acceptance\n" + json.dumps(legacy_record()) + "\n```\n"
        path = self.write("tasks/TRD-001-tasks.md", fm(verification="Pending", verification_result='""') + "\n# TRD-001任务清单\n\n## TASK-001：历史任务\n\n" + text)
        original = path.read_text()
        self.assertEqual(self.cli("tickets", "TRD-001").returncode, 0)
        self.assertEqual(path.read_text(), original)
        result = self.cli("task-acceptance", "TASK-001", "--result", "补验通过")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("json acceptance", path.read_text())
        self.assertEqual(vibe.index(vibe.scan(self.tmp))["TASK-001"].status, "Done")
        path.write_text(path.read_text().replace("status: Done", "status: Todo"))
        result = self.cli("task-update", "TASK-001", "--status", "Doing")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("task_schema", result.stdout + result.stderr)

    def test_schema1_done_is_unchanged_and_does_not_block_current_task(self):
        path = self.tmp / "tasks/TRD-001-tasks.md"
        legacy = "\n## TASK-002：旧任务\n\n" + fm(id="TASK-002",title="旧任务",type="TASK",status="Done",owner="orchestrator",
            repos=["demo-backend"],covers=["TD-001-01"],blocked_by=[],updated="2026-12-03")
        legacy += "\n### 交付行为\n\n已有行为。\n\n### 验收标准\n\n- [x] 旧标准\n"
        path.write_text(path.read_text() + legacy)
        result = self.done()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(path.read_text().endswith(legacy))

    def test_two_file_framework_bootstrap_does_not_require_acceptance_module(self):
        directory = self.tmp / "bootstrap"
        directory.mkdir()
        for filename in ("vibe.py", "vibe_framework.py"):
            shutil.copyfile(ROOT / "scripts" / filename, directory / filename)
        result = subprocess.run([sys.executable,str(directory / "vibe.py"),"framework","init"],cwd=directory,capture_output=True,text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("init 需要 --source", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


    def test_read_only_scenario_can_explain_no_data_setup_or_cleanup(self):
        self.record["data"].update(数据内容="只读健康检查，无业务记录", 初始化入口="不适用：读取健康接口不创建数据",
                                   清理入口="不适用：未创建任何业务数据")
        self.save()
        self.check("prepared")
        self.record["data"]["就绪检查"] = "不适用"
        self.save()
        self.check("prepared", success=False)

    def test_prepared_rejects_symlinked_parent_directory(self):
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "TASK-001"
            shutil.copytree(self.tmp / "acceptance/TASK-001", external)
            shutil.rmtree(self.tmp / "acceptance/TASK-001")
            (self.tmp / "acceptance/TASK-001").symlink_to(external, target_is_directory=True)
            self.check("prepared", success=False)

    def test_python_function_entry_supported_and_not_implemented_branch_is_not_empty_stub(self):
        test = self.tmp / "acceptance/TASK-001/test_permission.py"
        test.write_text("def test_revoked(client):\n    response = client.query_hearings()\n    assert response.status_code == 403\n")
        self.record["scenarios"][0]["测试入口"] = "acceptance/TASK-001/test_permission.py#test_revoked"
        self.save()
        self.check("prepared")
        fixture = self.tmp / "acceptance/TASK-001/fixtures.py"
        fixture.write_text(fixture.read_text().replace("return client.create_test_user()",
            "if client is None:\n        raise NotImplementedError('缺少测试客户端')\n    return client.create_test_user()"))
        self.check("prepared")

    def test_previous_unreferenced_run_kept_without_invalidating_current_evidence(self):
        old = copy.deepcopy(self.record["runs"][0])
        old.update(id="RUN-99", 脚本版本="e" * 40, **{"demo-backend": "f" * 40})
        self.record["runs"].append(old)
        self.save()
        self.check()

    def test_missing_business_version_or_test_change_review_rejected(self):
        record = copy.deepcopy(self.record)
        del record["runs"][0]["demo-frontend"]
        self.save(record=record)
        self.check(success=False)
        self.record["changes"] = ""
        self.save()
        self.check(success=False)


    def test_class_method_entry_must_match_the_declared_class(self):
        script = self.tmp / "acceptance/TASK-001/test_permission.py"
        script.write_text(script.read_text().replace("class PermissionAcceptance", "class OtherAcceptance"))
        self.check("prepared", success=False)

    def test_internal_file_symlink_is_not_an_actual_prepared_script(self):
        script = self.tmp / "acceptance/TASK-001/test_permission.py"
        real = script.with_name("permission_actual.py")
        script.rename(real)
        script.symlink_to(real.name)
        self.check("prepared", success=False)
