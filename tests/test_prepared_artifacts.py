"""准备门禁必须核验真实产物，不能由说明文字或环境阻塞绕过。"""
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from acceptance_markdown import acceptance_document, markdown_body, write_python_assets
from test_vibe import vibe


class PreparedArtifactsTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.record = acceptance_document()
        write_python_assets(self.root)

    def check(self, phase='prepared'):
        body = markdown_body(self.record)
        doc = SimpleNamespace(meta={'task_schema': '3', 'task_kind': 'implementation', 'repos': ['demo-backend']},
                              body=body, text=body, path=self.root / 'tasks/TRD-001-tasks.md')
        return vibe.vibe_acceptance.check(doc, phase, root=self.root)

    def internal(self, body='assertEquals(403, client.revoke());', annotation='@Test', class_annotation=''):
        self.record['scenarios'][0].update(验收方式='内部集成', 例外原因='真实事务故障需测试侧注入',
            测试入口='acceptance/TASK-001/test_permission.py#PermissionAcceptance.test_revoked',
            内部测试入口='acceptance/TASK-001/java/PermissionIT.java#PermissionIT.revoked')
        path = self.root / 'acceptance/TASK-001/java/PermissionIT.java'
        path.parent.mkdir(exist_ok=True)
        path.write_text('import org.junit.jupiter.api.Test;\n'+class_annotation+'\nclass PermissionIT {\n'
            + annotation+'\n void revoked() { '+body+' }\n}\n')
        return path

    def manual(self):
        path = self.root / 'acceptance/TASK-001/manual.md'
        path.write_text('# 固定人工步骤\n\n## AC-01\n\n1. 使用独立测试账号登录，确认首次查询返回200。\n'
                        '2. 撤销该账号查询权限，用同一令牌再次查询，核对403且无业务数据。\n'
                        '3. 恢复并删除本次账号，保存脱敏观察及实际版本。\n')
        self.record['scenarios'][0].update(验收方式='人工', 例外原因='浏览器人工核对',
            测试入口='acceptance/TASK-001/manual.md#AC-01')
        return path

    def test_missing_internal_test_is_rejected_even_with_a_real_python_driver(self):
        self.internal().unlink()
        self.assertTrue(self.check(), '内部用例尚不存在，不能靠Python驱动占位通过')

    def test_internal_method_must_exist_in_declared_class(self):
        p = self.internal()
        p.write_text(p.read_text().replace('void revoked()', 'void another()'))
        self.assertTrue(self.check())
        p.write_text('@Test class OtherIT { @Test void revoked() { assertEquals(403, actual()); } }')
        self.assertTrue(self.check())

    def test_disabled_empty_and_tautological_internal_tests_are_not_ready(self):
        for body, annotation, class_annotation in [('', '@Test', ''), ('return;', '@Test', ''),
                ('assertTrue(true);', '@Test', ''), ('throw new UnsupportedOperationException();', '@Test', ''),
                ('assertEquals(403, actual());', '@Test @Disabled', ''),
                ('assertEquals(403, actual());', '@Test', '@Disabled'),
                ('assertEquals(403, actual());', '', '')]:
            with self.subTest(body=body, annotation=annotation, cls=class_annotation):
                self.internal(body, annotation, class_annotation)
                self.assertTrue(self.check())

    def test_parameterized_junit_array_annotations_preserve_method_detection(self):
        self.internal('assertEquals(403, client.revoke());', '@ParameterizedTest @ValueSource(ints = {1, 5, 8})')
        self.assertEqual(self.check(), [])

    def test_nested_class_method_cannot_impersonate_the_declared_outer_class(self):
        p = self.internal()
        p.write_text('class PermissionIT { class NestedIT { @Test void revoked() { assertEquals(403, actual()); } } }')
        self.assertTrue(self.check())

    def test_method_names_inside_comments_or_strings_are_not_tests(self):
        p = self.internal()
        p.write_text('class PermissionIT { /* @Test void revoked() { assertTrue(false); } */ '
                     'String fixture = "@Test void revoked() {}"; }')
        self.assertTrue(self.check())

    def test_real_internal_test_is_static_only_and_checks_fixtures_too(self):
        self.internal('assertEquals(403, client.revoke("{source}"));')
        self.assertEqual(self.check(), [])
        (self.root / 'acceptance/TASK-001/fixtures.py').write_text('def prepare():\n    pass\n')
        self.assertTrue(self.check())

    def test_python_scene_cannot_hide_missing_supplemental_internal_coverage(self):
        self.record['scenarios'][0]['内部测试入口'] = 'acceptance/TASK-001/java/MissingIT.java#MissingIT.revoked'
        self.assertTrue(self.check())

    def test_internal_scene_requires_actual_internal_entry(self):
        self.record['scenarios'][0].update(验收方式='内部集成', 例外原因='需故障注入')
        self.assertTrue(self.check())

    def test_real_manual_steps_are_required_instead_of_free_text(self):
        self.record['scenarios'][0].update(验收方式='人工', 例外原因='需要浏览器', 测试入口='实施时补充人工步骤')
        self.assertTrue(self.check())
        p = self.manual()
        self.assertEqual(self.check(), [])
        p.write_text('# AC-01\n\n待实施时补充。\n')
        self.assertTrue(self.check())

    def test_manual_step_path_cannot_escape_or_use_symlink(self):
        p = self.manual()
        outside = self.root / 'outside.md'
        outside.write_text(p.read_text())
        p.unlink(); p.symlink_to(outside)
        self.assertTrue(self.check())
        self.record['scenarios'][0]['测试入口'] = '../outside.md#AC-01'
        self.assertTrue(self.check())

    def test_preparation_incomplete_or_awaiting_decision_cannot_pass_prepared(self):
        for state in ('未完成', '待确认', '受阻'):
            with self.subTest(state=state):
                self.record['data'].update(准备状态=state, 受阻原因='测试尚未写完', 恢复条件='补齐测试')
                self.assertEqual(self.check('plan'), [])
                self.assertTrue(self.check())

    def test_external_execution_blocker_does_not_make_real_preparation_incomplete(self):
        self.record['data'].update(准备状态='已准备', 执行条件='受阻', 执行受阻原因='无第三方测试租户',
                                   执行恢复条件='提供测试租户后显式运行')
        self.assertEqual(self.check(), [])
        del self.record['data']['执行恢复条件']
        self.assertTrue(self.check('plan'))

    def test_all_supplemental_entries_are_checked_not_only_first(self):
        self.internal()
        self.record['scenarios'][0]['内部测试入口'] += '；acceptance/TASK-001/java/MissingIT.java#MissingIT.revoked'
        self.assertTrue(self.check())
