"""静态准备检查和验收样式的隔离/失败清理回归。"""
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_vibe import ROOT, vibe
from acceptance_markdown import acceptance_document, markdown_body, write_python_assets


class StaticPreparationTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        write_python_assets(self.root)
        record = acceptance_document()
        self.record = record
        body = markdown_body(record)
        self.doc = SimpleNamespace(meta={"task_schema": "3", "task_kind": "implementation",
            "repos": ["demo-backend", "demo-frontend"]}, body=body, text=body,
            path=self.root / "tasks/TRD-001-tasks.md")

    def check_record(self, phase="prepared"):
        """只刷新任务正文，不执行被验收代码。"""
        self.doc.body = self.doc.text = markdown_body(self.record)
        return vibe.vibe_acceptance.check(self.doc, phase, root=self.root)

    def test_non_python_methods_need_no_scripts_or_exception(self):
        for method in ("人工", "代码评审", "单元测试", "浏览器自动化", "内部集成"):
            with self.subTest(method=method):
                self.record["scenarios"][0].update(验收方式=method, 测试入口="现有检查入口",
                    执行命令="按固定步骤核对实际结果", 选择依据="覆盖本任务的可观察结果", 证据要求="报告或评审记录")
                self.record["data"] = {"数据内容": "不适用：现有检查无需额外准备数据"}
                self.assertEqual(self.check_record(), [])

    def test_no_data_must_explain_why_it_is_not_applicable(self):
        self.record["scenarios"][0]["验收方式"] = "代码评审"
        for value in ("不适用", "不适用：", "不适用：TODO", ""):
            with self.subTest(value=value):
                self.record["data"] = {"数据内容": value}
                self.assertTrue(self.check_record("plan"))

    def test_python_without_external_dependencies_needs_no_fixture(self):
        self.record["data"] = {"数据内容": "不适用：纯计算使用内存输入，不访问数据库或服务"}
        self.assertTrue(self.check_record())
        self.record["data"]["就绪检查"] = "不适用：纯计算不依赖外部服务"
        self.assertEqual(self.check_record(), [])

    def test_planned_data_may_be_pending_but_cannot_claim_ready_or_passed(self):
        self.record["data"]["准备状态"] = "待准备"
        self.assertEqual(self.check_record("plan"), [])
        self.assertTrue(self.check_record("prepared"))
        self.assertTrue(self.check_record("delivery"))
        self.record["results"][0]["结果"] = "受阻"
        self.record["runs"][0].update(结果="受阻", 原因="数据库不可达", 恢复条件="配置恢复后准备数据")
        self.assertEqual(self.check_record("delivery"), [])

    def test_blocked_data_cannot_support_passed_scenarios(self):
        self.record["scenarios"][0]["验收方式"] = "内部集成"
        self.record["data"].update(准备状态="受阻", 受阻原因="数据库不可达", 恢复条件="恢复测试库")
        self.assertTrue(self.check_record("prepared"))
        self.assertTrue(self.check_record("delivery"))
        self.record["results"][0]["结果"] = "受阻"
        self.record["runs"][0].update(结果="受阻", 原因="数据库不可达", 恢复条件="恢复测试库")
        self.assertEqual(self.check_record("delivery"), [])

    def test_empty_data_dependency_inherits_task_data(self):
        self.record["scenarios"][0]["数据依赖"] = ""
        self.assertEqual(self.check_record("plan"), [])
        self.record["data"]["准备状态"] = "待准备"
        self.assertTrue(self.check_record("delivery"))

    def test_pending_data_blocks_only_scenarios_that_depend_on_it(self):
        import copy
        self.record["data"]["准备状态"] = "待准备"
        self.record["results"][0]["结果"] = "受阻"
        self.record["runs"][0].update(结果="受阻", 原因="数据库不可达", 恢复条件="恢复测试库")
        scenario = copy.deepcopy(self.record["scenarios"][0])
        scenario.update(id="AC-02", 验收方式="代码评审", 数据依赖="不适用：只核对配置映射，无需真实库",
                        测试入口="配置映射评审清单", 执行命令="核对配置映射")
        self.record["scenarios"].append(scenario)
        run = copy.deepcopy(self.record["runs"][0])
        run.update(id="RUN-02", 结果="通过")
        self.record["runs"].append(run)
        self.record["results"].append({"id": "AC-02", "结果": "通过", "执行记录": "RUN-02"})
        self.assertEqual(self.check_record("delivery"), [])
        # 同一任务确实依赖数据库的场景不能复用无数据声明绕过准备。
        scenario["数据依赖"] = "使用任务数据"
        self.assertTrue(self.check_record("delivery"))
        scenario["数据依赖"] = "不适用"
        self.assertTrue(self.check_record("plan"))

    def test_blocked_run_does_not_require_unavailable_python_assets_at_delivery(self):
        import shutil
        shutil.rmtree(self.root / "acceptance")
        self.record["results"][0]["结果"] = "受阻"
        self.record["runs"][0].update(结果="受阻", 原因="测试环境不可用", 恢复条件="人工提供配置后补验")
        self.assertEqual(self.check_record("delivery"), [])
        self.assertTrue(self.check_record("prepared"))
        self.record["results"][0]["结果"] = "通过"
        self.record["runs"][0]["结果"] = "通过"
        self.assertTrue(self.check_record("delivery"))

    def test_mixed_task_still_checks_python_assets_for_unblocked_scenarios(self):
        import copy
        import shutil
        scenario = copy.deepcopy(self.record["scenarios"][0])
        scenario.update(id="AC-02", 验收方式="人工", 测试入口="人工检查布局", 执行命令="打开页面检查")
        self.record["scenarios"].append(scenario)
        run = copy.deepcopy(self.record["runs"][0])
        run.update(id="RUN-02", 结果="受阻", 原因="无浏览器环境", 恢复条件="取得浏览器后检查")
        self.record["runs"].append(run)
        self.record["results"].append({"id": "AC-02", "结果": "受阻", "执行记录": "RUN-02"})
        shutil.rmtree(self.root / "acceptance")
        self.assertTrue(self.check_record("delivery"))

    def test_unconditional_skip_decorators_are_not_ready_tests(self):
        for decorator in ('unittest.skip("待实现")', 'unittest.skipIf(True, "未实现")'):
            with self.subTest(decorator=decorator):
                path = self.root / 'acceptance/TASK-001/test_permission.py'
                path.write_text('import unittest\nclass PermissionAcceptance(unittest.TestCase):\n'
                    f'    @{decorator}\n'
                    '    def test_revoked(self):\n        self.assertEqual(self.client.get().status, 403)\n')
                self.assertTrue(vibe.vibe_acceptance.check(self.doc, 'prepared', root=self.root))
        path.write_text('import unittest\n@unittest.skip("待实现")\nclass PermissionAcceptance(unittest.TestCase):\n'
            '    def test_revoked(self):\n        self.assertEqual(self.client.get().status, 403)\n')
        self.assertTrue(vibe.vibe_acceptance.check(self.doc, 'prepared', root=self.root))

    def test_unconditional_skip_in_test_body_is_not_ready(self):
        path = self.root / 'acceptance/TASK-001/test_permission.py'
        path.write_text('import unittest\nclass PermissionAcceptance(unittest.TestCase):\n'
            '    def test_revoked(self):\n        self.skipTest("待实现")\n        self.assertEqual(self.client.get().status, 403)\n')
        self.assertTrue(vibe.vibe_acceptance.check(self.doc, 'prepared', root=self.root))


class AcceptanceTemplateTest(unittest.TestCase):
    def test_data_target_requires_explicit_test_environment_and_allowed_host(self):
        module = runpy.run_path(str(ROOT / 'templates/acceptance/fixtures.py.tmpl'))
        base = {"ACCEPTANCE_ENV": "test", "ACCEPTANCE_BASE_URL": "http://127.0.0.1:8081",
                "ACCEPTANCE_ALLOWED_HOSTS": "127.0.0.1", "ACCEPTANCE_READY_PATH": "/health"}
        for change in ({"ACCEPTANCE_ENV": "prod"}, {"ACCEPTANCE_ALLOWED_HOSTS": "other.invalid"},
                       {"ACCEPTANCE_BASE_URL": "http://user:secret@127.0.0.1:8081"},
                       {"ACCEPTANCE_READY_PATH": "//other.invalid/health"}):
            with self.subTest(change=change), patch.dict(os.environ, {**base, **change}, clear=True):
                with self.assertRaises(RuntimeError):
                    module['load_config']()
        with patch.dict(os.environ, base, clear=True):
            self.assertEqual(module['load_config']()['base_url'], base['ACCEPTANCE_BASE_URL'])

    def test_partially_prepared_data_is_cleaned_when_setup_raises(self):
        cleaned = []
        def prepare(config, state):
            state['user_id'] = 'owned-by-this-run'
            raise RuntimeError('创建后续数据失败')
        fixture = SimpleNamespace(load_config=lambda: {}, wait_ready=lambda config: True,
                                  prepare=prepare, cleanup=lambda config, state: cleaned.append(dict(state)))
        with patch.dict('sys.modules', {'fixtures': fixture}):
            module = runpy.run_path(str(ROOT / 'templates/acceptance/test_acceptance.py.tmpl'))
        result = unittest.TestResult()
        module['AcceptanceTest']('test_ac_01').run(result)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(cleaned, [{'user_id': 'owned-by-this-run'}])

    def test_keyboard_interrupt_during_prepare_or_test_still_cleans_data(self):
        for phase in ('prepare', 'test'):
            cleaned = []
            def prepare(config, state):
                state['user_id'] = 'owned-by-this-run'
                if phase == 'prepare':
                    raise KeyboardInterrupt()
            fixture = SimpleNamespace(load_config=lambda: {}, wait_ready=lambda config: True,
                                      prepare=prepare, cleanup=lambda config, state: cleaned.append(dict(state)))
            with patch.dict('sys.modules', {'fixtures': fixture}):
                module = runpy.run_path(str(ROOT / 'templates/acceptance/test_acceptance.py.tmpl'))
            def interrupt_test(case):
                raise KeyboardInterrupt()
            module['AcceptanceTest'].test_ac_01 = interrupt_test
            with self.subTest(phase=phase), self.assertRaises(KeyboardInterrupt):
                module['AcceptanceTest']('test_ac_01').run(unittest.TestResult())
            with self.subTest(cleanup=phase):
                self.assertEqual(cleaned, [{'user_id': 'owned-by-this-run'}], phase)
