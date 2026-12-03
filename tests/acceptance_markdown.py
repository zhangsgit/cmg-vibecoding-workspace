"""Markdown验收夹具：仅用于门禁测试，不作为真实业务验收证据。"""
from pathlib import Path


def acceptance_document(task_id="TASK-001", repos=("demo-backend", "demo-frontend")):
    """返回可编辑的测试描述，Git SHA为固定夹具值。"""
    versions = {repo: char * 40 for repo, char in zip(repos, "ab")}
    versions["workspace"] = "d" * 40
    return {
        "scenarios": [{"id": "AC-01", "title": "撤权后立即拒绝", "前置条件": "启用用户有查询权限且令牌有效",
            "操作": "首次查询成功后撤权，再用同一令牌请求", "预期结果": "首次200，撤权后403且不含业务数据",
            "验收方式": "Python", "测试入口": f"acceptance/{task_id}/test_permission.py#PermissionAcceptance.test_revoked",
            "执行命令": f"python3 -m unittest discover -s acceptance/{task_id} -p 'test_*.py'"}],
        "data": {"数据内容": "独立测试用户、角色和授权", "初始化入口": f"acceptance/{task_id}/fixtures.py#prepare",
            "清理入口": f"acceptance/{task_id}/fixtures.py#cleanup", "隔离方式": "临时数据库、UUID标识；串行隔离",
            "初始化时机": "应用迁移并就绪后创建，提交事务再请求", "就绪检查": f"acceptance/{task_id}/fixtures.py#wait_ready",
            "执行环境": "隔离MySQL和本机身份服务替身，禁止生产库", "准备状态": "已准备"},
        "unit": "mvn -B test",
        "versions": versions,
        "runs": [{"id": "RUN-01", "执行目录": ".", "执行命令": f"python3 -m unittest discover -s acceptance/{task_id}",
            "执行环境": "隔离MySQL、身份服务替身", "执行时间": "2026-12-03T10:00:00+08:00", "脚本版本": "d" * 40,
            **{repo: versions[repo] for repo in repos}, "结果": "通过", "证据": "acceptance/reports/task-001.txt", "数据清理": "按本次ID清理完成"}],
        "results": [{"id": "AC-01", "结果": "通过", "执行记录": "RUN-01"}],
        "changes": "验收测试未修改，评审已核对需求覆盖和实际证据"
    }


def markdown_body(record):
    """生成和模板一致的Markdown章节，保持执行结果与计划分开。"""
    def bullets(values):
        return "\n".join(f"- {key}：{value}" for key, value in values.items() if key not in ("id", "title"))
    scenarios = "\n\n".join(
        f"#### {row['id']}：{row['title']}\n\n" + bullets(row) for row in record["scenarios"])
    runs = "\n\n".join(f"#### {row['id']}\n\n" + bullets(row) for row in record["runs"])
    results = "\n\n".join(f"#### {row['id']}\n\n" + bullets(row) for row in record["results"])
    return ("### 交付行为\n\n按每次请求的实际权限决定是否返回庭审数据。\n\n"
        "### 验收标准\n\n" + scenarios + "\n\n### 测试数据准备\n\n" + bullets(record["data"])
        + "\n\n### 实施验证\n\n- 单元测试命令：" + record["unit"]
        + "\n\n### 交付版本\n\n" + bullets(record["versions"])
        + "\n\n### 验收执行记录\n\n" + runs + "\n\n### 逐项验收结果\n\n" + results
        + "\n\n### 测试变更说明\n\n" + record["changes"] + "\n")


def write_python_assets(root: Path, task_id="TASK-001"):
    """创建只供静态检查的Python夹具，门禁不得导入或执行它们。"""
    directory = root / "acceptance" / task_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "test_permission.py").write_text(
        "import unittest\n\nclass PermissionAcceptance(unittest.TestCase):\n"
        "    def test_revoked(self):\n"
        "        response = self.client.query_hearings()\n"
        "        self.assertEqual(response.status_code, 403)\n", encoding="utf-8")
    (directory / "fixtures.py").write_text(
        "def prepare(client):\n    return client.create_test_user()\n\n"
        "def cleanup(client, user):\n    client.delete_test_user(user.id)\n\n"
        "def wait_ready(client):\n    return client.health()\n", encoding="utf-8")
