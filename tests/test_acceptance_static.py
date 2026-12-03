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
        body = markdown_body(record)
        self.doc = SimpleNamespace(meta={"task_schema": "3", "task_kind": "implementation",
            "repos": ["demo-backend", "demo-frontend"]}, body=body, text=body,
            path=self.root / "tasks/TRD-001-tasks.md")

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
