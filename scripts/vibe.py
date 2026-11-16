#!/usr/bin/env python3
"""vibe.py —— AI 研发协作框架的文档校验 / 生成 / 追踪 / 门禁 / 审批工具。

仅依赖 Python 3 标准库。用法：

    python3 scripts/vibe.py new PRD --title "标题" [--lite] [--refs BRD-001,BRD-002] [--slug name]
    python3 scripts/vibe.py lint
    python3 scripts/vibe.py gate TRD-001
    python3 scripts/vibe.py trace [--write]
    python3 scripts/vibe.py status [--brief]
    python3 scripts/vibe.py approve TRD-001 --by 张三        # 仅限人类在终端执行
    python3 scripts/vibe.py reopen PRD-001 --reason "原因"   # 仅限人类在终端执行

全局参数 --root 指定项目根目录（含 config/project.yaml），默认自当前目录向上查找。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------- 常量

FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent

TYPES = {
    # 类型: (目录, ID 正则)
    "BRD": ("docs/brd", r"BRD-\d{3}"),
    "PRD": ("docs/prd", r"PRD-\d{3}"),
    "UXD": ("docs/ux", r"UXD-\d{3}"),
    "TRD": ("docs/trd", r"TRD-\d{3}"),
    "ADR": ("docs/adr", r"ADR-\d{4}"),
    "API": ("docs/api", r"API-\d{3}"),
    "TASK": ("tasks", r"TASK-\d{3}"),
    "TEST": ("docs/testing", r"TEST-\d{3}"),
    "BUG": ("docs/testing/bugs", r"BUG-\d{3}"),
    "REL": ("docs/release", r"REL-\d{3}"),
    "INC": ("docs/ops", r"INC-\d{3}"),
    "RETRO": ("docs/retro", r"RETRO-\d{3}"),
}

DOC_STATUSES = ["Draft", "InReview", "Approved", "Superseded", "Deprecated"]
TASK_STATUSES = ["Todo", "Doing", "Blocked", "Review", "Done"]
BUG_STATUSES = ["Open", "Fixing", "Verified", "Closed"]
NON_APPROVABLE = {"TASK", "BUG"}

REQUIRED_KEYS = ["id", "title", "type", "status", "owner", "updated"]

REQUIRED_SECTIONS = {
    "BRD": ["背景", "目标", "用户与价值", "新闻稿", "FAQ", "范围", "成功指标", "风险", "待确认事项"],
    "PRD": ["背景与目标", "角色与场景", "功能范围", "功能需求", "业务规则", "异常与边界", "验收标准",
            "非功能需求", "依赖与风险", "待确认事项"],
    "PRD-lite": ["需求描述", "验收标准", "待确认事项"],
    "UXD": ["设计目标", "信息架构", "用户流程", "页面清单", "页面状态", "交互规则", "文案", "待确认事项"],
    "TRD": ["设计目标", "现状分析", "影响范围", "总体设计", "详细设计", "接口契约", "数据设计", "异常处理",
            "兼容性", "安全设计", "测试设计", "发布与回滚", "需求追踪", "备选方案", "待确认事项"],
    "TRD-lite": ["改动方案", "影响范围", "测试要点", "回滚方式", "待确认事项"],
    "ADR": ["背景", "决策", "备选方案", "后果"],
    "API": ["接口概览", "接口定义", "错误码", "兼容策略"],
    "TASK": ["目标", "输入文档", "范围", "验收标准", "依赖", "进展记录", "阻塞", "实现报告"],
    "TEST": ["测试范围", "测试策略", "测试用例", "测试结果", "结论"],
    "BUG": ["现象", "复现步骤", "期望结果", "实际结果", "根因", "修复"],
    "REL": ["发布内容", "发布步骤", "验证方案", "回滚方案", "风险"],
    "INC": ["影响", "时间线", "处置", "根因", "改进项"],
    "RETRO": ["回顾范围", "数据", "做得好的", "待改进", "改进项", "知识回灌"],
}

FILE_ID_RE = re.compile(r"^([A-Z]+-\d+)")
FR_DEF_RE = re.compile(r"^###\s+((?:FR|NFR)-\d{3})\b", re.M)
AC_DEF_RE = re.compile(r"^####\s+(AC-\d{3})\s*[（(]([^）)]*)[）)]", re.M)
TD_DEF_RE = re.compile(r"^###\s+(TD-(\d{3})-\d{2})\b", re.M)
FR_REF_RE = re.compile(r"\b(?:FR|NFR)-\d{3}\b")
BUG_REF_RE = re.compile(r"\bBUG-\d{3}\b")
FENCE_RE = re.compile(r"^```.*?^```", re.M | re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


class VibeError(Exception):
    """可预期的用户错误，CLI 打印中文信息并以退出码 1 结束。"""


@dataclass
class Doc:
    id: str
    type: str
    path: Path
    meta: dict
    body: str
    text: str
    clean: str = field(default="")  # 去掉代码块与注释后的正文，用于解析编号

    @property
    def status(self) -> str:
        return str(self.meta.get("status", ""))

    @property
    def refs(self) -> list:
        return as_list(self.meta.get("refs"))

    @property
    def covers(self) -> list:
        return as_list(self.meta.get("covers"))

    @property
    def lite(self) -> bool:
        return self.meta.get("track") == "lite"


# ---------------------------------------------------------------- 解析

def today() -> str:
    return _dt.date.today().isoformat()


def as_list(v) -> list:
    if v is None or v == "":
        return []
    return v if isinstance(v, list) else [v]


def _parse_value(raw: str):
    v = raw.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1]
    return v


def parse_front_matter(text: str) -> tuple[dict, str]:
    """解析扁平 YAML front matter；无 front matter 返回 ({}, 原文)。"""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, _, val = line.partition(":")
        if " #" in val and not val.strip().startswith(("'", '"')):
            val = val.split(" #", 1)[0]
        meta[key.strip()] = _parse_value(val)
    rest = text[end + 4:]
    return meta, rest[1:] if rest.startswith("\n") else rest


def set_meta(text: str, key: str, value: str) -> str:
    """在 front matter 中替换或插入一行 `key: value`。"""
    end = text.find("\n---", 4)
    head, tail = text[:end], text[end:]
    pat = re.compile(rf"^{re.escape(key)}:.*$", re.M)
    if pat.search(head):
        head = pat.sub(lambda _: f"{key}: {value}", head, count=1)
    else:
        head = head + f"\n{key}: {value}"
    return head + tail


def strip_noise(body: str) -> str:
    return COMMENT_RE.sub("", FENCE_RE.sub("", body))


def table_rows(text: str, first_cell: str) -> list[list[str]]:
    """返回首列匹配 first_cell 正则的表格行（单元格列表）。"""
    rows = []
    pat = re.compile(rf"^{first_cell}$")
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cells and pat.match(cells[0]):
            rows.append(cells)
    return rows


def h2_titles(text: str) -> list[str]:
    return [m.group(1).strip() for m in re.finditer(r"^##\s+(.+)$", text, re.M)]


def open_tbds(doc: Doc) -> list[list[str]]:
    return [r for r in table_rows(doc.clean, r"TBD-\d{3}") if "Open" in r[1:]]


def fr_defs(doc: Doc) -> list[str]:
    return FR_DEF_RE.findall(doc.clean)


def td_sections(doc: Doc) -> dict[str, list[str]]:
    """TD 编号 -> 该小节中引用的 FR/NFR 编号。"""
    result = {}
    matches = list(TD_DEF_RE.finditer(doc.clean))
    for i, m in enumerate(matches):
        start = m.end()
        nxt = re.compile(r"^#{1,3}\s", re.M).search(doc.clean, start)
        end = nxt.start() if nxt else len(doc.clean)
        result[m.group(1)] = sorted(set(FR_REF_RE.findall(doc.clean[start:end])))
    return result


def tc_rows(doc: Doc) -> list[dict]:
    rows = []
    for cells in table_rows(doc.clean, r"TC-\d{3}"):
        rows.append({
            "id": cells[0],
            "frs": FR_REF_RE.findall(cells[1]) if len(cells) > 1 else [],
            "result": cells[-1] if len(cells) > 2 else "",
            "row": " | ".join(cells),
        })
    return rows


# ---------------------------------------------------------------- 项目加载

def find_root(start: Path) -> Path:
    p = Path(start).resolve()
    for cand in [p, *p.parents]:
        if (cand / "config" / "project.yaml").is_file():
            return cand
    raise VibeError(f"未找到项目根目录（需包含 config/project.yaml）：{start}")


def scan(root: Path) -> list[Doc]:
    docs = []
    for base in ("docs", "tasks"):
        d = root / base
        if not d.is_dir():
            continue
        for path in sorted(d.rglob("*.md")):
            m = FILE_ID_RE.match(path.name)
            if not m:
                continue
            text = path.read_text(encoding="utf-8")
            meta, body = parse_front_matter(text)
            doc_id = str(meta.get("id") or m.group(1))
            doc_type = str(meta.get("type") or doc_id.split("-")[0])
            docs.append(Doc(doc_id, doc_type, path, meta, body, text, strip_noise(body)))
    return docs


def index(docs: list[Doc]) -> dict[str, Doc]:
    return {d.id: d for d in docs}


def repo_keys(root: Path) -> list[str] | None:
    p = root / "config" / "repositories.yaml"
    if not p.is_file():
        return None
    keys, inside = [], False
    for line in p.read_text(encoding="utf-8").splitlines():
        if re.match(r"^repositories:\s*$", line):
            inside = True
            continue
        if inside:
            if re.match(r"^\S", line):
                break
            m = re.match(r"^  ([\w-]+):\s*$", line)
            if m:
                keys.append(m.group(1))
    return keys


# ---------------------------------------------------------------- lint

def lint_doc(doc: Doc, all_ids: dict[str, Doc], root: Path) -> list[str]:
    rel = doc.path.relative_to(root)
    out = []

    def err(msg):
        out.append(f"{rel}: {msg}")

    if not doc.meta:
        err("缺少 YAML front matter")
        return out
    for k in REQUIRED_KEYS:
        if not doc.meta.get(k):
            err(f"front matter 缺少必填字段 {k}")
    if doc.type not in TYPES:
        err(f"未知文档类型 {doc.type}")
        return out
    folder, id_re = TYPES[doc.type]
    if not re.fullmatch(id_re, doc.id):
        err(f"ID {doc.id} 与类型 {doc.type} 的格式 {id_re} 不符")
    if not doc.path.name.startswith(doc.id):
        err(f"文件名 {doc.path.name} 应以 ID {doc.id} 开头")
    if doc.path.parent.relative_to(root).as_posix() != folder:
        err(f"{doc.type} 文档应放在 {folder}/ 下")

    statuses = TASK_STATUSES if doc.type == "TASK" else BUG_STATUSES if doc.type == "BUG" else DOC_STATUSES
    if doc.status and doc.status not in statuses:
        err(f"状态 {doc.status} 非法，可选：{' | '.join(statuses)}")
    if doc.status == "Approved" and not as_list(doc.meta.get("approvers")):
        err("状态为 Approved 但 approvers 为空（只能通过 vibe.py approve 审批）")
    for r in doc.refs:
        if r not in all_ids:
            err(f"refs 引用的文档 {r} 不存在")

    key = f"{doc.type}-lite" if doc.lite and f"{doc.type}-lite" in REQUIRED_SECTIONS else doc.type
    titles = h2_titles(doc.clean)
    for sec in REQUIRED_SECTIONS.get(key, []):
        if not any(sec in t for t in titles):
            err(f"缺少必填章节「{sec}」")

    if doc.type == "PRD":
        frs = fr_defs(doc)
        for dup in sorted({f for f in frs if frs.count(f) > 1}):
            err(f"需求编号 {dup} 重复定义")
        acs = AC_DEF_RE.findall(doc.clean)
        ac_ids = [a for a, _ in acs]
        for dup in sorted({a for a in ac_ids if ac_ids.count(a) > 1}):
            err(f"验收标准编号 {dup} 重复定义")
        covered = {f for _, refs in acs for f in FR_REF_RE.findall(refs)}
        for f in frs:
            if f.startswith("FR-") and f not in covered:
                err(f"{f} 没有对应的验收标准 AC（格式：#### AC-001（{f}）：标题）")
    if doc.type == "TRD":
        tds = [m.group(1) for m in TD_DEF_RE.finditer(doc.clean)]
        for dup in sorted({t for t in tds if tds.count(t) > 1}):
            err(f"设计项编号 {dup} 重复定义")
        num = doc.id.split("-")[1]
        for m in TD_DEF_RE.finditer(doc.clean):
            if m.group(2) != num:
                err(f"设计项 {m.group(1)} 的编号应以 TD-{num}- 开头")
    return out


def lint(root: Path) -> list[str]:
    docs = scan(root)
    issues = []
    seen: dict[str, Path] = {}
    for d in docs:
        if d.id in seen:
            issues.append(f"{d.path.relative_to(root)}: ID {d.id} 重复（已在 {seen[d.id].relative_to(root)} 中使用）")
        else:
            seen[d.id] = d.path
    ids = index(docs)
    all_tds = {td for d in docs if d.type == "TRD" for td in td_sections(d)}
    for d in docs:
        issues.extend(lint_doc(d, ids, root))
        for c in d.covers:
            if c.startswith("TD-") and c not in all_tds:
                issues.append(f"{d.path.relative_to(root)}: covers 中的设计项 {c} 不存在")
    return issues


# ---------------------------------------------------------------- 追踪

def _chains_to(doc: Doc, prd_id: str, ids: dict[str, Doc]) -> bool:
    if prd_id in doc.refs:
        return True
    return any(prd_id in ids[r].refs for r in doc.refs if r in ids)


def _fr_links(prd: Doc, docs: list[Doc], ids: dict[str, Doc]) -> dict[str, dict]:
    trds = [d for d in docs if d.type == "TRD" and prd.id in d.refs]
    tests = [d for d in docs if d.type == "TEST" and prd.id in d.refs]
    tasks = [d for d in docs if d.type == "TASK" and _chains_to(d, prd.id, ids)]
    td_map = {td: frs for t in trds for td, frs in td_sections(t).items()}
    links = {}
    for fr in fr_defs(prd):
        tds = sorted(td for td, frs in td_map.items() if fr in frs)
        tks = [t for t in tasks if fr in t.covers or any(td in t.covers for td in tds)]
        tcs = [r for t in tests for r in tc_rows(t) if fr in r["frs"]]
        links[fr] = {"tds": tds, "tasks": tks, "tcs": tcs, "has_trd": bool(trds)}
    return links


def trace(root: Path) -> str:
    docs = scan(root)
    ids = index(docs)
    prds = sorted((d for d in docs if d.type == "PRD"), key=lambda d: d.id)
    out = ["# 需求追踪矩阵", "", f"> 由 `python3 scripts/vibe.py trace --write` 生成于 {today()}，请勿手工编辑。", ""]
    if not prds:
        out.append("暂无 PRD。")
    for prd in prds:
        out += [f"## {prd.id} {prd.meta.get('title', '')}（{prd.status}）", "",
                "| 需求 | 设计项 | 任务 | 用例 | 缺口 |", "|---|---|---|---|---|"]
        for fr, ln in _fr_links(prd, docs, ids).items():
            gaps = []
            if not ln["tds"] and not prd.lite:
                gaps.append("无设计")
            if not ln["tasks"]:
                gaps.append("无任务")
            if not ln["tcs"]:
                gaps.append("无用例")
            elif any(r["result"] != "通过" for r in ln["tcs"]):
                gaps.append("用例未全部通过")
            tasks = ", ".join(f"{t.id}({t.status})" for t in ln["tasks"]) or "—"
            tcs = ", ".join(f"{r['id']}({r['result']})" for r in ln["tcs"]) or "—"
            out.append(f"| {fr} | {', '.join(ln['tds']) or '—'} | {tasks} | {tcs} | {'、'.join(gaps) or '✅'} |")
        out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------- 门禁

def gate(root: Path, doc_id: str) -> list[str]:
    docs = scan(root)
    ids = index(docs)
    doc = ids.get(doc_id)
    if doc is None:
        return [f"文档 {doc_id} 不存在"]
    fails = [i.split(": ", 1)[1] for i in lint(root) if i.startswith(str(doc.path.relative_to(root)) + ":")]

    for r in doc.refs:
        ref = ids.get(r)
        if ref and ref.type not in NON_APPROVABLE and ref.status != "Approved":
            fails.append(f"上游文档 {r} 状态为 {ref.status}，需先 Approved")
    for row in open_tbds(doc):
        fails.append(f"存在未关闭的待确认事项 {row[0]}：{row[1] if len(row) > 1 else ''}")

    if doc.type == "TRD" and not doc.lite:
        for prd_id in doc.refs:
            prd = ids.get(prd_id)
            if not prd or prd.type != "PRD":
                continue
            covered = {f for t in docs if t.type == "TRD" and prd_id in t.refs for frs in td_sections(t).values() for f in frs}
            for fr in fr_defs(prd):
                if fr not in covered:
                    fails.append(f"{prd_id}/{fr} 没有被任何设计项（TD）覆盖")
    if doc.type == "TASK":
        repo = str(doc.meta.get("repo", ""))
        keys = repo_keys(root)
        if not repo or repo == "待填写":
            fails.append("任务未指定 repo")
        elif keys is not None and repo not in keys and repo != "hub":
            fails.append(f"repo {repo} 不在 config/repositories.yaml 中（可选：{', '.join(keys)}，或 hub）")
        if doc.meta.get("track", "full") == "full" and not doc.covers:
            fails.append("full 轨道任务必须在 covers 中列出覆盖的 TD")
        if not doc.refs:
            fails.append("任务未在 refs 中关联上游 TRD / 设计卡 / BUG")
    if doc.type == "TEST":
        rows = tc_rows(doc)
        covered = {f for r in rows for f in r["frs"]}
        for prd_id in doc.refs:
            prd = ids.get(prd_id)
            if prd and prd.type == "PRD":
                for fr in fr_defs(prd):
                    if fr not in covered:
                        fails.append(f"{prd_id}/{fr} 没有测试用例覆盖")
        for r in rows:
            if r["result"] in ("未执行", "阻塞", ""):
                fails.append(f"用例 {r['id']} 结果为「{r['result'] or '空'}」")
            elif r["result"].startswith("失败") and not BUG_REF_RE.search(r["row"]):
                fails.append(f"用例 {r['id']} 失败但未关联 BUG")
    if doc.type == "REL" and not any(ids.get(r) and ids[r].type == "TEST" for r in doc.refs):
        fails.append("发布计划必须在 refs 中关联至少一个 TEST")
    return fails


# ---------------------------------------------------------------- 审批 / 变更（仅人类）

def _get(root: Path, doc_id: str) -> Doc:
    doc = index(scan(root)).get(doc_id)
    if doc is None:
        raise VibeError(f"文档 {doc_id} 不存在")
    return doc


def approve(root: Path, doc_id: str, by: str) -> None:
    doc = _get(root, doc_id)
    if doc.type in NON_APPROVABLE:
        raise VibeError(f"{doc.type} 不走审批流程，请直接流转状态")
    if not by.strip():
        raise VibeError("必须用 --by 指定审批人")
    fails = gate(root, doc_id)
    if fails:
        raise VibeError("门禁未通过，不能审批：\n  - " + "\n  - ".join(fails))
    approvers = as_list(doc.meta.get("approvers")) + [f"{by.strip()}({today()})"]
    text = set_meta(doc.text, "status", "Approved")
    text = set_meta(text, "approvers", "[" + ", ".join(approvers) + "]")
    text = set_meta(text, "updated", today())
    doc.path.write_text(text, encoding="utf-8")


def _bump(version: str) -> str:
    m = re.fullmatch(r"(\d+)\.(\d+)", version or "1.0")
    return f"{m.group(1)}.{int(m.group(2)) + 1}" if m else "1.1"


def reopen(root: Path, doc_id: str, reason: str) -> None:
    doc = _get(root, doc_id)
    if doc.status != "Approved":
        raise VibeError(f"{doc_id} 当前状态为 {doc.status}，只有 Approved 文档需要 reopen")
    if not reason.strip():
        raise VibeError("必须用 --reason 说明变更原因")
    ver = _bump(str(doc.meta.get("version", "1.0")))
    text = set_meta(doc.text, "status", "Draft")
    text = set_meta(text, "version", ver)
    text = set_meta(text, "updated", today())
    row = f"| {today()} | {ver} | reopen：{reason.strip()} | 待评估下游影响 |"
    if "## 变更记录" not in text:
        text = text.rstrip("\n") + "\n\n## 变更记录\n\n| 日期 | 版本 | 变更 | 影响 |\n|---|---|---|---|"
    text = text.rstrip("\n") + "\n" + row + "\n"
    doc.path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- 新建

def _template(root: Path, name: str) -> Path:
    for base in (root / "templates", FRAMEWORK_ROOT / "templates"):
        p = base / f"{name}.md"
        if p.is_file():
            return p
    raise VibeError(f"找不到模板 templates/{name}.md")


def new_doc(root: Path, doc_type: str, title: str, lite: bool = False, refs=(), slug: str = "") -> Path:
    doc_type = doc_type.upper()
    if doc_type not in TYPES:
        raise VibeError(f"未知文档类型 {doc_type}，可选：{', '.join(TYPES)}")
    if lite and doc_type not in ("PRD", "TRD"):
        raise VibeError("只有 PRD 与 TRD 有轻量模板（--lite）")
    folder, id_re = TYPES[doc_type]
    width = 4 if doc_type == "ADR" else 3
    nums = [int(d.id.split("-")[1]) for d in scan(root) if d.type == doc_type and re.fullmatch(id_re, d.id)]
    num = f"{(max(nums) + 1) if nums else 1:0{width}d}"
    doc_id = f"{doc_type}-{num}"
    tpl = _template(root, f"{doc_type}-lite" if lite else doc_type).read_text(encoding="utf-8")
    text = (tpl.replace("{{ID}}", doc_id).replace("{{TITLE}}", title)
            .replace("{{DATE}}", today()).replace("{{REFS}}", ", ".join(refs)).replace("{{NUM}}", num))
    name = f"{doc_id}-{slug}.md" if slug else f"{doc_id}.md"
    path = root / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------- 状态

def status(root: Path, brief: bool = False) -> str:
    docs = scan(root)
    if not docs:
        return "【项目状态】尚无正式文档。使用 /vibe-start <需求描述>（Codex 中为 $vibe-start）开始。"
    out = ["【项目状态】"]
    counts: dict[str, dict[str, int]] = {}
    for d in docs:
        counts.setdefault(d.type, {}).setdefault(d.status or "?", 0)
        counts[d.type][d.status or "?"] += 1
    out.append("文档：" + "；".join(
        f"{t} " + ", ".join(f"{s}×{n}" for s, n in sorted(c.items())) for t, c in sorted(counts.items())))
    review = [d for d in docs if d.status == "InReview"]
    if review:
        out.append("待人工审批：" + ", ".join(f"{d.id}《{d.meta.get('title', '')}》" for d in review))
    tbds = [(d, r) for d in docs for r in open_tbds(d)]
    if tbds:
        out.append(f"未关闭 TBD（{len(tbds)}）：")
        for d, r in tbds[: 10 if brief else None]:
            out.append(f"  - {d.id}/{r[0]} {r[1] if len(r) > 1 else ''}（负责人：{r[2] if len(r) > 2 else '?'}）")
    for st, label in (("Doing", "进行中任务"), ("Blocked", "阻塞任务"), ("Review", "评审中任务")):
        ts = [d for d in docs if d.type == "TASK" and d.status == st]
        if ts:
            out.append(f"{label}：" + ", ".join(f"{t.id}《{t.meta.get('title', '')}》" for t in ts))
    bugs = [d for d in docs if d.type == "BUG" and d.status in ("Open", "Fixing")]
    if bugs:
        out.append("未关闭缺陷：" + ", ".join(f"{b.id}({b.meta.get('severity', '?')})" for b in bugs))
    if not brief:
        issues = lint(root)
        out.append(f"lint：{'通过' if not issues else f'{len(issues)} 个问题，运行 vibe.py lint 查看'}")
    return "\n".join(out)


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vibe.py", description="AI 研发协作框架工具")
    ap.add_argument("--root", help="项目根目录（含 config/project.yaml）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="按模板新建文档")
    p.add_argument("type")
    p.add_argument("--title", required=True)
    p.add_argument("--lite", action="store_true")
    p.add_argument("--refs", default="")
    p.add_argument("--slug", default="")
    sub.add_parser("lint", help="校验所有文档")
    p = sub.add_parser("gate", help="检查文档门禁")
    p.add_argument("id")
    p = sub.add_parser("trace", help="生成需求追踪矩阵")
    p.add_argument("--write", action="store_true", help="写入 docs/traceability.md")
    p = sub.add_parser("status", help="项目状态")
    p.add_argument("--brief", action="store_true")
    p = sub.add_parser("approve", help="【仅人类】审批文档")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p = sub.add_parser("reopen", help="【仅人类】重新打开已批准文档")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    args = ap.parse_args(argv)

    try:
        root = find_root(Path(args.root) if args.root else Path.cwd())
        if args.root and root != Path(args.root).resolve():
            raise VibeError(f"--root 指定的目录缺少 config/project.yaml：{args.root}")
        if args.cmd == "new":
            refs = [r.strip() for r in args.refs.split(",") if r.strip()]
            path = new_doc(root, args.type, args.title, args.lite, refs, args.slug)
            print(f"已创建：{path.relative_to(root)}")
        elif args.cmd == "lint":
            issues = lint(root)
            for i in issues:
                print(f"❌ {i}")
            print(f"lint：{'通过' if not issues else f'{len(issues)} 个问题'}")
            return 1 if issues else 0
        elif args.cmd == "gate":
            fails = gate(root, args.id)
            if fails:
                print(f"❌ {args.id} 门禁未通过：")
                for f in fails:
                    print(f"  - {f}")
                return 1
            print(f"✅ {args.id} 门禁检查通过，可提交人工审批：python3 scripts/vibe.py approve {args.id} --by <姓名>")
        elif args.cmd == "trace":
            text = trace(root)
            if args.write:
                (root / "docs").mkdir(exist_ok=True)
                (root / "docs" / "traceability.md").write_text(text + "\n", encoding="utf-8")
                print("已写入 docs/traceability.md")
            else:
                print(text)
        elif args.cmd == "status":
            print(status(root, args.brief))
        elif args.cmd == "approve":
            approve(root, args.id, args.by)
            print(f"✅ {args.id} 已批准（审批人：{args.by}）")
        elif args.cmd == "reopen":
            reopen(root, args.id, args.reason)
            print(f"↩️  {args.id} 已重新打开为 Draft，请通知下游评估影响")
    except VibeError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
