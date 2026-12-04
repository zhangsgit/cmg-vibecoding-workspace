"""读取Markdown验收文档并静态检查workspace脚本，不导入或执行用户测试。"""
from __future__ import annotations

import ast
import datetime
import json
from pathlib import Path
import re

SCHEMA = "3"
STATUSES = ("Pending", "Passed", "Partial", "Blocked", "Failed")
HASH = re.compile(r"[0-9a-fA-F]{7,64}")
BLOCK = re.compile(r"^```json acceptance[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
STATE_NAMES = {"待执行": "Pending", "通过": "Passed", "失败": "Failed", "受阻": "Blocked"}
METHOD_NAMES = {"Python": "python", "人工": "manual", "内部集成": "internal",
                "代码评审": "review", "单元测试": "unit", "浏览器自动化": "browser"}


def current(doc) -> bool:
    """识别使用 Markdown 场景和验收记录的任务。"""
    return str(doc.meta.get("task_schema", "")) == SCHEMA


def modern(doc) -> bool:
    """兼容读取已发布的schema 2，不重写历史记录。"""
    return str(doc.meta.get("task_schema", "")) in ("2", SCHEMA)


def _visible(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"^```[^\n]*\n.*?^```[^\n]*$", "", text, flags=re.M | re.S)


def _sections(text: str, level: int, issues: list[str]) -> dict[str, str]:
    """按固定级别标题切分，拒绝重复章节而非静默覆盖。"""
    matches = list(re.finditer(rf"^{'#' * level}[ \t]+(.+)$", text, re.M))
    result = {}
    for index, match in enumerate(matches):
        name = match[1].strip()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        if name in result:
            issues.append(f"章节 {name} 重复")
        result[name] = text[match.end():end]
    return result


def _fields(text: str, context: str, issues: list[str]) -> dict[str, str]:
    """读取普通Markdown项目符号，支持字段值换行，不读取代码块或注释。"""
    result = {}
    previous = None
    for line in text.splitlines():
        match = re.match(r"^\s*-\s+([^：:]+)[：:][ \t]*(.*)$", line)
        if match:
            name = match[1].strip().strip("`")
            if name in result:
                issues.append(f"{context} 字段 {name} 重复")
            result[name] = match[2].strip().strip("`")
            previous = name
        elif line.strip() and not line.lstrip().startswith(("#", "-")) and previous:
            result[previous] += " " + line.strip()
        elif not line.strip():
            previous = None
    return result


def _numbered(text: str, prefix: str, issues: list[str]) -> list[tuple[str, str, dict]]:
    rows = []
    seen = set()
    for title, body in _sections(text, 4, issues).items():
        match = re.fullmatch(rf"({prefix}-\d{{2,}})(?:[：: \t]+(.*))?", title)
        if not match:
            issues.append(f"{title} 须使用 {prefix}-01 格式编号")
            continue
        ident = match[1]
        if ident in seen:
            issues.append(f"{ident} 编号重复")
        seen.add(ident)
        rows.append((ident, match[2] or "", _fields(body, ident, issues)))
    return rows


def _read_markdown(doc) -> tuple[dict, list[str]]:
    """将面向人的固定Markdown栏目转为内部校验模型，不要求用户维护JSON。"""
    issues = []
    sections = _sections(_visible(doc.body), 3, issues)
    data = _fields(sections.get("测试数据准备", ""), "测试数据准备", issues)
    implementation = _fields(sections.get("实施验证", ""), "实施验证", issues)
    plans = []
    for ident, title, fields in _numbered(sections.get("验收标准", ""), "AC", issues):
        plans.append({"id": ident, "title": title, "conditions": fields.get("前置条件", ""),
                      "action": fields.get("操作", ""), "expected": fields.get("预期结果", ""),
                      "method": METHOD_NAMES.get(fields.get("验收方式"), ""),
                      "entry": fields.get("测试入口", ""), "command": fields.get("执行命令", ""),
                      "exception": fields.get("例外原因", ""), "data": data.get("数据内容", ""),
                      "rationale": fields.get("选择依据", ""), "evidence_requirement": fields.get("证据要求", ""),
                      "data_dependency": fields.get("数据依赖") or "使用任务数据",
                      "cleanup": data.get("清理入口", ""), "environment": data.get("执行环境", "")})
    runs = []
    for ident, _, fields in _numbered(sections.get("验收执行记录", ""), "RUN", issues):
        versions = {repo: fields[repo] for repo in doc.meta.get("repos", []) if repo in fields}
        versions["workspace"] = fields.get("材料版本", fields.get("脚本版本", ""))
        runs.append({"id": ident, "directory": fields.get("执行目录", ""),
                     "command": fields.get("执行命令", ""), "environment": fields.get("执行环境", ""),
                     "executed_at": fields.get("执行时间", ""), "versions": versions,
                     "result": STATE_NAMES.get(fields.get("结果"), ""), "report": fields.get("证据", ""),
                     "data_cleanup": fields.get("数据清理", ""), "reason": fields.get("原因", ""),
                     "recovery": fields.get("恢复条件", "")})
    results = [{"id": ident, "status": STATE_NAMES.get(fields.get("结果"), ""),
                "run": fields.get("执行记录", "")}
               for ident, _, fields in _numbered(sections.get("逐项验收结果", ""), "AC", issues)]
    return {"plans": plans, "runs": runs, "results": results, "_data": data,
            "_implementation": implementation,
            "delivery_versions": _fields(sections.get("交付版本", ""), "交付版本", issues),
            "test_changes": sections.get("测试变更说明", "").strip()}, issues


def read_record(doc) -> tuple[dict, list[str]]:
    """新文档读取Markdown；旧JSON仅为历史兼容，不再要求测试基线。"""
    if current(doc):
        return _read_markdown(doc)
    text = re.sub(r"<!--.*?-->", "", doc.text, flags=re.S)
    matches = BLOCK.findall(text)
    if len(matches) != 1:
        return {}, ["旧格式任务须包含唯一验收记录；新任务请采用task_schema: 3的Markdown"]
    try:
        record = json.loads(matches[0])
    except (ValueError, RecursionError) as exc:
        return {}, [f"旧验收记录无效：{exc}"]
    return (record, []) if isinstance(record, dict) else ({}, ["旧验收记录必须为对象"])


def _rows(record: dict, name: str, issues: list[str]) -> dict[str, dict]:
    values = record.get(name, [])
    if not isinstance(values, list):
        issues.append(f"{name} 必须为列表")
        return {}
    rows = {}
    for value in values:
        if not isinstance(value, dict) or not isinstance(value.get("id"), str) or not value["id"].strip():
            issues.append(f"{name} 每项必须包含非空id")
            continue
        if value["id"] in rows:
            issues.append(f"{name} 编号 {value['id']} 重复")
        rows[value["id"]] = value
    return rows


def _required(row: dict, keys: tuple[str, ...], context: str, issues: list[str]) -> None:
    for key in keys:
        value = row.get(key)
        if not isinstance(value, str) or not value.strip() or value.strip() in ("待填写", "TODO", "执行后填写"):
            label = {"conditions": "前置条件", "action": "操作", "expected": "预期结果",
                     "entry": "测试入口", "command": "执行命令", "exception": "例外原因",
                     "title": "场景标题", "environment": "执行环境", "report": "证据",
                     "data_cleanup": "数据清理", "test_changes": "测试变更说明"}.get(key, key)
            issues.append(f"{context} 缺少 {label}")


def _not_applicable(value: str) -> bool:
    """不适用必须附有效原因，避免用空值或占位内容绕过准备检查。"""
    match = re.fullmatch(r"不适用[：:]\s*(\S.*?)\s*", value)
    return bool(match and match[1] not in ("待填写", "TODO", "执行后填写"))


def _uses_data(plan: dict, data: dict) -> bool:
    """场景默认继承任务数据，无数据依赖必须明确说明原因。"""
    return not (_not_applicable(plan.get("data_dependency", "使用任务数据"))
                or _not_applicable(data.get("数据内容", "")))


def _versions(value, repos: list, context: str, issues: list[str]) -> dict:
    if not isinstance(value, dict) or not value:
        issues.append(f"{context} 缺少版本记录")
        return {}
    for repo, version in value.items():
        if repo not in repos or not isinstance(version, str) or not HASH.fullmatch(version):
            issues.append(f"{context} {repo} 版本须为目标仓库的Git提交或代码树SHA")
    return value


def _placeholder(node) -> bool:
    body = [part for part in node.body
            if not (isinstance(part, ast.Expr) and isinstance(part.value, ast.Constant)
                    and isinstance(part.value.value, str))]
    if not body:
        return True
    for part in body:
        if isinstance(part, ast.Pass):
            continue
        if isinstance(part, ast.Expr) and isinstance(part.value, ast.Constant) and part.value.value is Ellipsis:
            continue
        if isinstance(part, ast.Return) and (part.value is None or isinstance(part.value, ast.Constant) and part.value.value is None):
            continue
        if isinstance(part, ast.Raise):
            target = part.exc.func if isinstance(part.exc, ast.Call) else part.exc
            if isinstance(target, ast.Name) and target.id == "NotImplementedError":
                continue
        if isinstance(part, ast.Assert) and isinstance(part.test, ast.Constant) and part.test.value is True:
            continue
        if (isinstance(part, ast.Expr) and isinstance(part.value, ast.Call)
                and isinstance(part.value.func, ast.Attribute) and part.value.func.attr == "assertTrue"
                and part.value.args and isinstance(part.value.args[0], ast.Constant)
                and part.value.args[0].value is True):
            continue
        return False
    return True


def _call_name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return _call_name(node.value) + "." + node.attr
    return ""


def _skip_decorator(node) -> bool:
    """只识别显式的无条件跳过，不求值动态环境或用户表达式。"""
    call = node if isinstance(node, ast.Call) else None
    name = _call_name(call.func if call else node).rsplit(".", 1)[-1]
    if name == "skip":
        return True
    if call and call.args and isinstance(call.args[0], ast.Constant):
        condition = call.args[0].value
        return (name in ("skipIf", "skipif") and condition is True
                or name == "skipUnless" and condition is False)
    return False


def _body_skips(node) -> bool:
    return any(isinstance(part, ast.Expr) and isinstance(part.value, ast.Call)
               and (_call_name(part.value.func).endswith(".skipTest")
                    or _call_name(part.value.func) == "pytest.skip") for part in node.body)


def _python_entry(root: Path, value: str, context: str, issues: list[str], *, optional: bool = False) -> None:
    """静态读取局部文件和函数AST，拒绝越界、符号链接及明显占位代码。"""
    if optional and _not_applicable(value):
        return
    name, separator, qualified = value.partition("#")
    relative = Path(name)
    if (not separator or not qualified or relative.is_absolute() or ".." in relative.parts
            or "\\" in name or not relative.parts or relative.parts[0] != "acceptance"
            or relative.suffix != ".py"):
        issues.append(f"{context} 须引用workspace acceptance/下的Python文件#函数")
        return
    try:
        workspace = root.resolve()
        path = workspace / relative
        cursor = workspace
        for part in relative.parts:
            cursor /= part
            if cursor.is_symlink():
                raise ValueError("不接受符号链接入口")
        if not path.resolve(strict=True).is_relative_to(workspace / "acceptance"):
            raise ValueError("入口越出acceptance目录")
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=name)
    except (OSError, RuntimeError, ValueError, SyntaxError) as exc:
        issues.append(f"{context} Python入口不可用：{exc}")
        return
    functions = {}
    def visit(nodes, prefix="", skipped=False):
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                disabled = skipped or any(_skip_decorator(item) for item in node.decorator_list)
                if isinstance(node, ast.ClassDef):
                    visit(node.body, prefix + node.name + ".", disabled)
                else:
                    functions[prefix + node.name] = (node, disabled)
    visit(tree.body)
    found = functions.get(qualified)
    if found is None:
        issues.append(f"{context} 找不到函数 {qualified}")
    elif found[1] or _body_skips(found[0]):
        issues.append(f"{context} {qualified} 无条件跳过，不能算已准备")
    elif _placeholder(found[0]):
        issues.append(f"{context} {qualified} 仍是空实现或占位测试")


def check(doc, phase: str = "plan", *, root: Path | None = None) -> list[str]:
    """计划查文档，prepared查真实准备代码，交付查逐项证据；不执行命令。"""
    if phase not in ("plan", "prepared", "evidence", "delivery"):
        return [f"不支持检查阶段 {phase}，使用plan/prepared/delivery"]
    if not modern(doc):
        return ["继续实施前须采用task_schema: 3的Markdown任务文档，历史Done无需迁移"]
    issues = []
    if doc.meta.get("task_kind") not in ("implementation", "verification"):
        issues.append("task_kind 必须为 implementation 或 verification")
    record, errors = read_record(doc)
    if errors:
        return issues + errors
    plans = _rows(record, "plans", issues)
    if not plans:
        issues.append("至少需要一项AC-01验收场景")
    if current(doc):
        for ident, plan in plans.items():
            _required(plan, ("title", "conditions", "action", "expected", "entry", "command"), ident, issues)
            if plan.get("method") not in METHOD_NAMES.values():
                issues.append(f"{ident} 验收方式须为" + "/".join(METHOD_NAMES))
            # 兼容已发布的 schema 3。新栏目一旦填写，仍拒绝空占位。
            for field in ("rationale", "evidence_requirement"):
                if plan.get(field):
                    _required(plan, (field,), ident, issues)
            dependency = plan.get("data_dependency", "使用任务数据")
            if dependency != "使用任务数据" and not _not_applicable(dependency):
                issues.append(f"{ident} 数据依赖须为使用任务数据或不适用：具体原因")
        data = record["_data"]
        _required(data, ("数据内容",), "测试数据准备", issues)
        no_data = _not_applicable(data.get("数据内容", ""))
        if not no_data:
            _required(data, ("初始化入口", "清理入口", "隔离方式", "初始化时机", "就绪检查", "执行环境", "准备状态"), "测试数据准备", issues)
        if not no_data and data.get("准备状态") not in ("待准备", "已准备", "受阻"):
            issues.append("准备状态须为待准备、已准备或受阻")
        if data.get("准备状态") == "受阻":
            _required(data, ("受阻原因", "恢复条件"), "测试数据准备", issues)
        if not no_data and data.get("准备状态") != "已准备" and phase != "plan":
            # 计划允许后续准备，受阻交接也保留真实状态；通过记录不能跳过准备。
            states = {row["id"]: row.get("status") for row in record.get("results", [])}
            if any(_uses_data(plan, data) and (phase == "prepared" or states.get(ident) != "Blocked")
                   for ident, plan in plans.items()):
                issues.append("测试数据尚未准备完成，验收前须完成适用准备")
        _required(record["_implementation"], ("单元测试命令",), "实施验证", issues)
    else:
        section = re.search(r"^## 验收标准[ \t]*\n(.*?)(?=^## |\Z)", doc.clean, re.M | re.S)
        ids = re.findall(r"^\s*- \[[ xX]\][ \t]+(AC-\d{2,})\b", section[1] if section else "", re.M)
        if len(ids) != len(set(ids)):
            issues.append("验收标准编号重复")
        if set(ids) != plans.keys():
            issues.append("验收计划与标准编号不一致")
        for ident, plan in plans.items():
            _required(plan, ("entry", "command", "data", "cleanup", "environment"), ident, issues)
    if phase == "plan":
        return issues
    if phase == "prepared" and not current(doc):
        return issues + ["未完成旧任务须迁移到task_schema: 3再检查测试准备"]
    if current(doc):
        workspace = root or doc.path.parent.parent
        results = _rows(record, "results", issues) if phase in ("evidence", "delivery") else {}
        # 环境受阻可以交接实现；只豁免受阻场景的文件准备，不豁免其证据记录。
        python_plans = {ident: plan for ident, plan in plans.items()
                        if plan.get("method") == "python" and results.get(ident, {}).get("status") != "Blocked"}
        for ident, plan in python_plans.items():
            _python_entry(workspace, plan.get("entry", ""), ident, issues)
        if python_plans:
            data = record["_data"]
            fields = ["就绪检查"]
            if any(_uses_data(plan, data) for plan in python_plans.values()):
                fields += ["初始化入口", "清理入口"]
            for field in fields:
                _python_entry(workspace, record["_data"].get(field, ""), field, issues,
                              optional=True)
    if phase == "prepared":
        return issues
    return issues + _evidence(doc, record, plans, phase)


def _evidence(doc, record: dict, plans: dict, phase: str) -> list[str]:
    """逐项关联运行记录，并同时核对验收脚本与业务交付版本。"""
    issues = []
    runs = _rows(record, "runs", issues)
    results = _rows(record, "results", issues)
    repos = list(doc.meta.get("repos", [])) + (["workspace"] if current(doc) else [])
    delivery = _versions(record.get("delivery_versions"), repos, "交付", issues)
    for repo in repos:
        if repo not in delivery:
            issues.append(f"交付版本缺少 {repo}")
    _required(record, ("test_changes",), "测试变更说明", issues)
    for ident, run in runs.items():
        fields = ("directory", "command", "executed_at", "report")
        _required(run, fields + (("environment", "data_cleanup") if current(doc) else ()), ident, issues)
        report = run.get("report", "")
        if isinstance(report, str) and (report.startswith(("/", "~", "file:")) or re.match(r"^[A-Za-z]:", report)):
            issues.append(f"{ident} 证据须为项目相对路径或团队链接")
        try:
            if datetime.datetime.fromisoformat(run.get("executed_at", "").replace("Z", "+00:00")).tzinfo is None:
                raise ValueError("缺少时区")
        except (AttributeError, TypeError, ValueError):
            issues.append(f"{ident} 执行时间须为含时区的ISO时间")
        _versions(run.get("versions"), repos, ident, issues)
        if current(doc) and "workspace" not in run.get("versions", {}):
            issues.append(f"{ident} 缺少workspace验收材料版本")
        if run.get("result") not in ("Passed", "Failed", "Blocked"):
            issues.append(f"{ident} 执行结果无效")
        if run.get("result") in ("Failed", "Blocked"):
            _required(run, ("reason",), ident, issues)
        if run.get("result") == "Blocked":
            _required(run, ("recovery",), ident, issues)
    for ident in plans.keys() - results.keys():
        issues.append(f"{ident} 缺少逐项验收结果")
    for ident in results.keys() - plans.keys():
        issues.append(f"{ident} 没有对应验收场景")
    covered = set()
    for ident, result in results.items():
        state = result.get("status")
        if state not in ("Passed", "Failed", "Blocked"):
            issues.append(f"{ident} 仍待执行或结果无效")
        if phase == "delivery" and state == "Failed":
            issues.append(f"{ident} 验收失败，修复后才能完成实现")
        run_id = result.get("run")
        run = runs.get(run_id) if isinstance(run_id, str) else None
        if run is None:
            issues.append(f"{ident} 缺少有效执行记录")
            continue
        if run.get("result") != state:
            issues.append(f"{ident} 与执行记录结果不一致")
        versions = run.get("versions")
        if isinstance(versions, dict):
            covered.update(versions)
            for repo, sha in versions.items():
                if sha != delivery.get(repo):
                    issues.append(f"{ident} {repo} 被测版本与交付版本不一致，须重新验证")
    for repo in repos:
        if repo not in covered:
            issues.append(f"{repo} 缺少当前结果引用的被测版本")
    return issues


def summary(doc) -> str:
    """汇总逐项结果，环境受阻与实现完成分别表达。"""
    record, errors = read_record(doc)
    if errors:
        return "Pending"
    issues = []
    plans = _rows(record, "plans", issues)
    results = _rows(record, "results", issues)
    if issues or not plans:
        return "Pending"
    states = [results.get(ident, {}).get("status", "Pending") for ident in plans]
    if "Failed" in states:
        return "Failed"
    if all(state == "Passed" for state in states):
        return "Passed"
    if "Passed" in states:
        return "Partial"
    return "Blocked" if all(state == "Blocked" for state in states) else "Pending"


def sync_checklist(doc, text: str) -> str:
    """新Markdown只有逐项结果；旧文档补验时继续同步历史勾选。"""
    if current(doc):
        return text
    record, _ = read_record(doc)
    results = {row["id"]: row["status"] for row in record.get("results", [])}
    def section(match):
        def checkbox(row):
            mark = "x" if results.get(row[2]) == "Passed" else " "
            return f"{row[1]}[{mark}] {row[2]}{row[3]}"
        return match[1] + re.sub(r"^(\s*- )\[[ xX]\][ \t]+(AC-\d{2,})(.*)$", checkbox, match[2], flags=re.M)
    return re.sub(r"(^### 验收标准[ \t]*\n)(.*?)(?=^### |\Z)", section, text, flags=re.M | re.S)
