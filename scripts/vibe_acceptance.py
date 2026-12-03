"""任务验收记录的纯校验：不执行命令，不访问第三方或任意报告路径。"""
from __future__ import annotations

import datetime
import json
import re

SCHEMA = "2"
STATUSES = ("Pending", "Passed", "Partial", "Blocked", "Failed")
METHODS = {"unit", "integration", "browser", "manual", "check"}
HASH = re.compile(r"[0-9a-fA-F]{7,64}")
BLOCK = re.compile(r"^```json acceptance[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)


def modern(doc) -> bool:
    """新格式独立于清单版本，允许同一清单保留历史任务。"""
    return str(doc.meta.get("task_schema", "")) == SCHEMA


def read_record(doc) -> tuple[dict, list[str]]:
    """只读取唯一的验收 JSON 块；忽略说明注释中的示例。"""
    text = re.sub(r"<!--.*?-->", "", doc.text, flags=re.S)
    matches = BLOCK.findall(text)
    if len(matches) != 1:
        return {}, ["必须包含唯一的 ```json acceptance 验收记录块"]
    try:
        record = json.loads(matches[0])
    except (ValueError, RecursionError) as exc:
        return {}, [f"验收记录 JSON 无效：{exc}"]
    if not isinstance(record, dict):
        return {}, ["验收记录必须为 JSON 对象"]
    return record, []


def _rows(record: dict, name: str, issues: list[str]) -> dict[str, dict]:
    """建立带编号的索引，并拒绝重复编号与错误类型。"""
    values = record.get(name, [])
    if not isinstance(values, list):
        issues.append(f"{name} 必须为列表")
        return {}
    rows = {}
    for value in values:
        if not isinstance(value, dict) or not isinstance(value.get("id"), str) or not value["id"].strip():
            issues.append(f"{name} 每项必须为对象且包含非空 id")
            continue
        if value["id"] in rows:
            issues.append(f"{name} 编号 {value['id']} 重复")
        rows[value["id"]] = value
    return rows


def _required(row: dict, keys: tuple[str, ...], context: str, issues: list[str]) -> None:
    for key in keys:
        if not isinstance(row.get(key), str) or not row[key].strip():
            issues.append(f"{context} 缺少非空字符串 {key}")


def _report(row: dict, context: str, issues: list[str]) -> None:
    """证据可使用项目相对路径或团队链接，禁止仅留机器私有绝对路径。"""
    _required(row, ("report",), context, issues)
    value = row.get("report")
    if isinstance(value, str) and (value.startswith(("/", "~", "file:")) or re.match(r"^[A-Za-z]:", value)):
        issues.append(f"{context} report 应为项目相对路径或团队可访问链接")


def _versions(value, repos: list, context: str, issues: list[str]) -> dict:
    if not isinstance(value, dict) or not value:
        issues.append(f"{context} 缺少被测版本映射")
        return {}
    for repo, version in value.items():
        if repo not in repos or not isinstance(version, str) or not HASH.fullmatch(version):
            issues.append(f"{context} 版本必须为目标仓库对应的 Git SHA：{repo}")
    return value


def check(doc, phase: str = "plan") -> list[str]:
    """分阶段检查计划、基线、证据与交付；受阻可以交接，失败不可完成实现。"""
    if not modern(doc):
        return ["继续实施前须补齐 task_schema: 2 及验收记录；历史 Done 任务无需迁移"]
    issues = []
    if doc.meta.get("task_kind") not in ("implementation", "verification"):
        issues.append("task_kind 必须为 implementation 或 verification")
    record, errors = read_record(doc)
    if errors:
        return issues + errors
    plans = _rows(record, "plans", issues)
    # 编号只从验收标准正文读取，避免把 JSON 或注释中的编号误算为标准。
    section = re.search(r"^## 验收标准[ \t]*\n(.*?)(?=^## |\Z)", doc.clean, re.M | re.S)
    lines = re.findall(r"^\s*- \[([ xX])\][ \t]+(.+)$", section[1] if section else "", re.M)
    ids = []
    checked = {}
    for mark, line in lines:
        match = re.match(r"(AC-\d{2,})(?=[^A-Za-z0-9-]|$)[ \t：:、.-]*(.*)", line)
        if not match or not match[2].strip():
            issues.append("每项验收标准须包含 AC-01 格式的编号及条件、行为和预期结果")
        else:
            ids.append(match[1])
            checked[match[1]] = mark.lower() == "x"
    if not ids:
        issues.append("验收标准至少需要一项带编号的行为")
    if len(set(ids)) != len(ids):
        issues.append("验收标准编号重复")
    for ident in sorted(set(ids) - plans.keys()):
        issues.append(f"{ident} 缺少验收计划")
    for ident in sorted(plans.keys() - set(ids)):
        issues.append(f"{ident} 验收计划没有对应标准")
    for ident, plan in plans.items():
        _required(plan, ("entry", "command", "data", "cleanup", "environment"), ident, issues)
        if not isinstance(plan.get("method"), str) or plan["method"] not in METHODS:
            issues.append(f"{ident} method 必须为 {'/'.join(sorted(METHODS))}")
    if phase == "plan":
        return issues

    baselines = _rows(record, "baselines", issues)
    repos = doc.meta.get("repos", [])
    for ident, baseline in baselines.items():
        kind = baseline.get("kind")
        if kind not in ("new", "existing", "manual"):
            issues.append(f"基线 {ident} kind 必须为 new/existing/manual")
        if baseline.get("repo") not in repos:
            issues.append(f"基线 {ident} repo 必须是目标仓库")
        if kind in ("new", "existing"):
            commit = baseline.get("commit")
            if not isinstance(commit, str) or not HASH.fullmatch(commit):
                issues.append(f"基线 {ident} 缺少有效 commit")
        if kind == "manual":
            _required(baseline, ("reference",), f"基线 {ident}", issues)
        first = baseline.get("first_result")
        if first not in ("Passed", "ExpectedFailure", "Blocked"):
            issues.append(f"基线 {ident} first_result 必须为 Passed/ExpectedFailure/Blocked")
        _report(baseline, f"基线 {ident}", issues)
        if first in ("ExpectedFailure", "Blocked"):
            _required(baseline, ("reason",), f"基线 {ident}", issues)
        if first == "Blocked":
            _required(baseline, ("recovery",), f"基线 {ident}", issues)
    for ident, plan in plans.items():
        baseline_id = plan.get("baseline")
        baseline = baselines.get(baseline_id) if isinstance(baseline_id, str) else None
        if baseline is None:
            issues.append(f"{ident} 未关联有效测试基线")
        elif plan.get("method") not in ("manual", "check") and baseline.get("kind") == "manual":
            issues.append(f"{ident} 自动化验收不能仅关联人工基线")
    if phase == "baseline":
        return issues

    runs = _rows(record, "runs", issues)
    results = _rows(record, "results", issues)
    delivery = _versions(record.get("delivery_versions"), repos, "交付", issues)
    for repo in repos:
        if repo not in delivery:
            issues.append(f"交付版本缺少目标仓库 {repo}")
    _required(record, ("test_changes",), "验收记录", issues)
    for ident, run in runs.items():
        _required(run, ("directory", "command", "executed_at"), ident, issues)
        _report(run, ident, issues)
        try:
            timestamp = datetime.datetime.fromisoformat(run.get("executed_at", ""))
            if timestamp.tzinfo is None:
                raise ValueError("缺少时区")
        except (TypeError, ValueError):
            issues.append(f"{ident} executed_at 须为含时区的 ISO 时间")
        _versions(run.get("versions"), repos, ident, issues)
        if run.get("result") not in ("Passed", "Failed", "Blocked"):
            issues.append(f"{ident} result 必须为 Passed/Failed/Blocked")
        if run.get("result") in ("Failed", "Blocked"):
            _required(run, ("reason",), ident, issues)
        if run.get("result") == "Blocked":
            _required(run, ("recovery",), ident, issues)
    for ident in sorted(set(ids) - results.keys()):
        issues.append(f"{ident} 缺少逐项验收结果")
    for ident in sorted(results.keys() - set(ids)):
        issues.append(f"{ident} 结果没有对应验收标准")
    for ident, result in results.items():
        state = result.get("status")
        if phase == "delivery" and checked.get(ident) and state != "Passed":
            issues.append(f"{ident} 尚未通过，验收清单不能勾选")
        if state not in ("Pending", "Passed", "Failed", "Blocked"):
            issues.append(f"{ident} status 无效")
        if state == "Pending":
            issues.append(f"{ident} 仍为 Pending，应执行或记录受阻及恢复条件")
            continue
        if phase == "delivery" and state == "Failed":
            issues.append(f"{ident} 验收失败，修复后才能完成实现")
        run_id = result.get("run")
        run = runs.get(run_id) if isinstance(run_id, str) else None
        if run is None:
            issues.append(f"{ident} 缺少有效执行记录 run")
            continue
        if run.get("result") != state:
            issues.append(f"{ident} 验收结果与执行记录不一致")
        versions = run.get("versions")
        if isinstance(versions, dict):
            for repo, version in versions.items():
                if version != delivery.get(repo):
                    issues.append(f"{ident} {repo} 被测版本与交付版本不一致，须重新验证")
    # 全部交付仓库均须被当前逐项结果引用，孤立的旧运行记录不能补齐覆盖。
    referenced = {result.get("run") for result in results.values() if isinstance(result.get("run"), str)}
    tested = {repo for ident, run in runs.items() if ident in referenced and isinstance(run.get("versions"), dict)
              for repo in run["versions"]}
    for repo in repos:
        if repo not in tested:
            issues.append(f"{repo} 缺少当前验收结果引用的被测版本")
    return issues


def summary(doc) -> str:
    """从逐项结果计算验收状态，不把实现 Done 当成验收通过。"""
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
    if "Pending" in states or any(state not in STATUSES for state in states):
        return "Pending"
    return "Blocked"


def sync_checklist(doc, text: str) -> str:
    """以逐项证据同步勾选，避免 Done 与验收清单留下矛盾记录。"""
    record, _ = read_record(doc)
    results = {row["id"]: row["status"] for row in record.get("results", [])}

    def section(match):
        def checkbox(row):
            mark = "x" if results.get(row[2]) == "Passed" else " "
            return f"{row[1]}[{mark}] {row[2]}{row[3]}"
        return match[1] + re.sub(
            r"^(\s*- )\[[ xX]\][ \t]+(AC-\d{2,})(.*)$", checkbox, match[2], flags=re.M)

    return re.sub(r"(^### 验收标准[ \t]*\n)(.*?)(?=^### |\Z)", section, text, flags=re.M | re.S)
