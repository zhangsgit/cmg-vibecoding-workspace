#!/usr/bin/env python3
"""vibe.py —— AI 研发协作框架的文档校验 / 生成 / 追踪 / 门禁 / 审批工具。

仅依赖 Python 3 标准库。用法：

    python3 scripts/vibe.py new PRD --title "标题"
    python3 scripts/vibe.py new TRD --title "技术方案" --refs PRD-001
    python3 scripts/vibe.py init-project TRD-001 [--check]
    python3 scripts/vibe.py gate TRD-001 --ready
    python3 scripts/vibe.py tickets TRD-001
    python3 scripts/vibe.py gate TASK-001 --ready
    python3 scripts/vibe.py lint
    python3 scripts/vibe.py gate TRD-001
    python3 scripts/vibe.py trace [--write]
    python3 scripts/vibe.py status [--brief]
    python3 scripts/vibe.py approve TRD-001 --by 张三        # 仅限人类在终端执行
    python3 scripts/vibe.py reopen PRD-001 --reason "原因"   # 仅限人类在终端执行
    python3 scripts/vibe.py reopen-info PRD-001 --reason "原因"  # 展示聊天确认对象
    python3 scripts/vibe.py review-reopen PRD-001 --by 张三 --version 1.0 --reason "原因" --snapshot <指纹>
    python3 scripts/vibe.py repos sync [backend ...] [--all]   # 批量克隆 / 更新业务仓库
    python3 scripts/vibe.py repos status                       # 各业务仓库分支与改动
    python3 scripts/vibe.py repos lock [--release REL-001]     # 发布时锁定各仓库提交到 repos.lock
    python3 scripts/vibe.py repos checkout [--lock 文件]       # 按锁定文件还原各仓库版本
    python3 scripts/vibe.py framework status                   # 框架当前版本、可升级版本、本地改动
    python3 scripts/vibe.py framework upgrade [--to X] [--dry-run]  # 升级框架文件（三方合并，先建议 --dry-run）
    python3 scripts/vibe.py framework adopt --version X [--source URL]  # 给手工复制框架的项目补登记版本
    python3 scripts/vibe.py framework init --source URL [--version X]   # 在空目录按清单初始化框架

全局参数 --root 指定项目根目录（含 config/project.yaml），默认自当前目录向上查找。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import TYPE_CHECKING

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vibe_framework  # noqa: E402
# 兼容只复制两个主脚本的 framework 引导入口；业务命令仍要求完整安装。
try:
    import vibe_acceptance  # noqa: E402
except ModuleNotFoundError as exc:
    if exc.name != "vibe_acceptance":
        raise
    vibe_acceptance = None

if TYPE_CHECKING:
    from vibe_init_project import ProjectSeed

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
    "TASK": ("tasks", r"TASK-\d{3,}"),
    "TEST": ("docs/testing", r"TEST-\d{3}"),
    "BUG": ("docs/testing/bugs", r"BUG-\d{3}"),
    "REL": ("docs/release", r"REL-\d{3}"),
    "INC": ("docs/ops", r"INC-\d{3}"),
    "RETRO": ("docs/retro", r"RETRO-\d{3}"),
}

# 历史文档仍用 TYPES 校验和追踪。只有当前模板支持新建。
CREATABLE_TYPES = ("PRD", "TRD", "API", "TASK")

DOC_STATUSES = ["Draft", "InReview", "Approved", "Superseded", "Deprecated"]
TASK_STATUSES = ["Todo", "Doing", "Blocked", "Done"]
TASK_TRANSITIONS = {
    "Todo": {"Doing", "Blocked"},
    "Doing": {"Doing", "Done", "Blocked"},
    "Blocked": {"Todo"},
    "Done": set(),
}
VERIFICATION_STATUSES = ("Pending", "Passed", "Failed", "Partial", "Blocked")
BUG_STATUSES = ["Open", "Fixing", "Verified", "Closed"]
NON_APPROVABLE = {"TASK", "BUG"}

REQUIRED_KEYS = ["id", "title", "type", "status", "owner", "updated"]

REQUIRED_SECTIONS = {
    "BRD": ["背景", "目标", "用户与价值", "新闻稿", "FAQ", "范围", "成功指标", "风险", "待确认事项"],
    "PRD": ["背景与目标", "成功指标", "角色与场景", "功能范围", "功能需求", "业务规则", "状态模型", "异常与边界",
            "验收标准", "非功能需求", "依赖与风险", "待确认事项"],
    "PRD-lite": ["需求描述", "验收标准", "待确认事项"],
    "UXD": ["设计目标", "信息架构", "用户流程", "页面清单", "页面状态", "交互规则", "文案", "待确认事项"],
    "TRD": ["设计目标", "现状分析", "影响范围", "总体设计", "详细设计", "接口契约", "数据设计", "异常处理",
            "兼容性", "安全设计", "测试设计", "发布与回滚", "需求追踪", "备选方案", "待确认事项"],
    "TRD-lite": ["改动方案", "影响范围", "测试要点"],
    "ADR": ["背景", "决策", "备选方案", "后果"],
    "API": ["接口概览", "接口定义", "错误码", "兼容策略"],
    "TEST": ["测试范围", "测试策略", "测试用例", "测试结果", "结论"],
    "BUG": ["现象", "复现步骤", "期望结果", "实际结果", "根因", "修复"],
    "REL": ["发布内容", "发布步骤", "验证方案", "回滚方案", "风险"],
    "INC": ["影响", "时间线", "处置", "根因", "改进项"],
    "RETRO": ["回顾范围", "数据", "做得好的", "待改进", "改进项", "知识回灌"],
}

DEFAULT_SECTIONS = {
    "PRD": ["背景与目标", "功能范围", "功能需求", "验收标准"],
    "TRD": ["现状分析", "影响范围", "详细设计", "验证要点"],
}

FILE_ID_RE = re.compile(r"^([A-Z]+-\d+)")
TASK_LIST_SUFFIX = "-tasks.md"
TASK_LIST_RE = re.compile(rf"TRD-\d{{3}}{re.escape(TASK_LIST_SUFFIX)}")
TASK_ENTRY_RE = re.compile(r"^##[ \t]+(TASK-\d{3,})(?=[ \t：:\n]|$)[^\n]*(?:\n|$)", re.M)
FR_DEF_RE = re.compile(r"^###\s+((?:FR|NFR)-\d{3})\b", re.M)
AC_DEF_RE = re.compile(r"^####\s+(AC-\d{3})\s*[（(]([^）)]*)[）)]", re.M)
TD_DEF_RE = re.compile(r"^###\s+(TD-(\d{3})-\d{2})\b", re.M)
FR_REF_RE = re.compile(r"\b(?:FR|NFR)-\d{3}\b")
BUG_REF_RE = re.compile(r"\bBUG-\d{3}\b")
FENCE_RE = re.compile(r"^```.*?^```", re.M | re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)

# PRD 写作质量检查（standards/11-PRD规范.md 规则三、六、十一）
FROZEN_STATUSES = {"Approved", "Superseded", "Deprecated"}   # 已定稿文档不做新增的写作检查，避免升级规范后被迫 reopen
PRD_NEW_SECTIONS = {"成功指标", "状态模型"}                     # 规范升级新增的章节，同上
AC_PRIORITY_RE = re.compile(r"(?<![A-Za-z0-9])P[0-2](?![0-9])")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
URL_RE = re.compile(r"https?://[^\s)>|]+")
UNRESOLVED_RE = re.compile(r"(?<![A-Za-z])(?:TBC|TBA|TODO|TBD(?![-A-Za-z]))(?![A-Za-z])|待定|待确认|待讨论|待补充|[？?]")
VAGUE_WORDS = ["合理", "适当", "尽量", "尽可能", "灵活", "友好", "及时", "酌情", "视情况", "必要时", "若干", "大概",
               "一般情况下", "等等"]
VAGUE_RE = re.compile("|".join(VAGUE_WORDS))
UNRESOLVED_SKIP_SECTIONS = ("待确认事项", "变更记录")
VAGUE_CHECK_SECTIONS = ("需求描述", "功能需求", "业务规则", "状态模型", "异常与边界", "验收标准", "非功能需求")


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
    task_span: tuple[int, int] | None = None  # 在任务文档中，本节元数据及正文的起止位置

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
    def ticket(self) -> bool:
        return self.type == "TASK"

    @property
    def blockers(self) -> list:
        return as_list(self.meta.get("blocked_by"))

    @property
    def acceptance_blockers(self) -> list:
        """只有依赖前置验收结论时填写，与实现完成依赖分开。"""
        return as_list(self.meta.get("acceptance_blocked_by"))

    @property
    def lite(self) -> bool:
        return self.meta.get("track") == "lite"

    @property
    def default_workflow(self) -> bool:
        """兼容新旧默认模板，附加待确认章节不将新 TRD 误判为旧完整轨道。"""
        if self.type == "TRD" and "track" not in self.meta:
            titles = h2_titles(self.clean)
            if any("现状与目标" in title or "实施与验证" in title for title in titles):
                return True
        return self.type in DEFAULT_SECTIONS and "track" not in self.meta and not any(
            "待确认事项" in title for title in h2_titles(self.clean)
        )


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
        if v[0] == '"':
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                pass  # 保留既有文档中双引号包裹的字面值。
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


def h2_sections(text: str) -> list[tuple[str, str]]:
    """按二级标题切分：[(标题, 正文)]；第一个二级标题之前的内容标题为空串。"""
    parts = re.split(r"^##\s+(.+)$", text, flags=re.M)
    out = [("", parts[0])]
    for i in range(1, len(parts) - 1, 2):
        out.append((parts[i].strip(), parts[i + 1]))
    return out


def _scan_lines(text: str, pattern: re.Pattern) -> list[tuple[str, str]]:
    """返回 [(命中词, 所在行)]；忽略标题行、行内代码与 URL。"""
    hits = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        plain = URL_RE.sub("", INLINE_CODE_RE.sub("", line))
        m = pattern.search(plain)
        if m:
            hits.append((m.group(0), line.strip()[:60]))
    return hits


def prd_quality_issues(doc: Doc) -> list[str]:
    """检查 PRD 的未决表述、模糊词和旧轨道的验收优先级。"""
    out = []
    default_workflow = doc.default_workflow
    if not default_workflow:
        for ac, refs in AC_DEF_RE.findall(doc.clean):
            if not AC_PRIORITY_RE.search(refs):
                out.append(f"{ac} 未标注优先级（格式：#### {ac}（{refs.strip() or 'FR-001'}，P0）：标题，可选 P0 / P1 / P2）")
    for title, text in h2_sections(doc.clean):
        if not any(k in title for k in UNRESOLVED_SKIP_SECTIONS):
            for word, line in _scan_lines(text, UNRESOLVED_RE):
                action = "请先确认规则并写入结论" if default_workflow else "请移入待确认事项表并引用 TBD 编号"
                out.append(f"正文出现未决标记「{word}」，{action}：{line}")
        if any(k in title for k in VAGUE_CHECK_SECTIONS):
            for word, line in _scan_lines(text, VAGUE_RE):
                out.append(f"「{title}」中出现模糊词「{word}」，请改为可判断的条件或数值：{line}")
    return out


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
    """加载正式文档，并将每份任务清单展开为可独立查询的任务。"""
    docs = []
    d = root / "docs"
    for path in sorted(d.rglob("*.md")):
        if path.is_relative_to(d / "requirements"):
            continue  # 原始需求可能沿用 PRD 编号，保持原名也不进入正式文档门禁。
        m = FILE_ID_RE.match(path.name)
        if not m:
            continue
        text = path.read_text(encoding="utf-8")
        meta, body = parse_front_matter(text)
        doc_id = str(meta.get("id") or m.group(1))
        doc_type = str(meta.get("type") or doc_id.split("-")[0])
        docs.append(Doc(doc_id, doc_type, path, meta, body, text, strip_noise(body)))
    for path in task_list_paths(root):
        docs.extend(task_entries(path, path.read_text(encoding="utf-8")))
    return docs


def task_list_path(root: Path, trd_id: str) -> Path:
    """返回指定 TRD 的任务清单路径。"""
    return root / "tasks" / f"{trd_id}{TASK_LIST_SUFFIX}"


def task_list_paths(root: Path) -> list[Path]:
    """列出按 TRD 编号保存的任务清单。"""
    return sorted(p for p in (root / "tasks").glob("*.md") if TASK_LIST_RE.fullmatch(p.name))


def task_entries(path: Path, text: str) -> list[Doc]:
    """在原文定位任务小节，保留位置供状态更新，忽略代码块和注释中的示例标题。"""
    def mask(match):
        return re.sub(r"[^\n]", " ", match.group())

    list_meta, body = parse_front_matter(text)
    start_of_body = len(text) - len(body) if list_meta else 0
    visible = COMMENT_RE.sub(mask, FENCE_RE.sub(mask, text))
    headings = list(TASK_ENTRY_RE.finditer(visible, start_of_body))
    docs = []
    for i, heading in enumerate(headings):
        start = heading.end()
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        start += len(text[start:end]) - len(text[start:end].lstrip("\n"))
        entry = text[start:end]
        meta, body = parse_front_matter(entry)
        if meta:
            meta.setdefault("id", heading.group(1))
            meta.setdefault("type", "TASK")
            meta.setdefault("refs", [path.name.removesuffix(TASK_LIST_SUFFIX)])
        clean = re.sub(r"^###(?=[ \t])", "##", strip_noise(body), flags=re.M)
        docs.append(Doc(heading.group(1), "TASK", path, meta, body, entry, clean, (start, end)))
    return docs


def index(docs: list[Doc]) -> dict[str, Doc]:
    return {d.id: d for d in docs}


def unique_doc(docs: list[Doc], doc_id: str) -> Doc:
    """只在编号无歧义时返回文档，防止命令操作到另一份清单。"""
    matches = [doc for doc in docs if doc.id == doc_id]
    if not matches:
        raise VibeError(f"文档 {doc_id} 不存在")
    if len(matches) > 1:
        raise VibeError(f"文档 {doc_id} 重复，无法确定要操作的文档")
    return matches[0]


def load_repos(root: Path) -> dict[str, dict] | None:
    """解析 config/repositories.yaml 的 repositories 段：{键: {字段: 值}}。文件不存在返回 None。"""
    p = root / "config" / "repositories.yaml"
    if not p.is_file():
        return None
    repos: dict[str, dict] = {}
    cur, inside = None, False
    for raw in p.read_text(encoding="utf-8").splitlines():
        if raw.lstrip().startswith("#") or not raw.strip():
            continue
        line = re.sub(r"\s+#.*$", "", raw)
        if re.match(r"^repositories:\s*$", line):
            inside = True
            continue
        if not inside:
            continue
        if re.match(r"^\S", line):
            break
        m = re.match(r"^  ([\w-]+):\s*$", line)
        if m:
            cur = m.group(1)
            repos[cur] = {}
            continue
        m = re.match(r"^    ([\w-]+):\s*(.*)$", line)
        if m and cur:
            value = m.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            repos[cur][m.group(1)] = value
    return repos


def repo_keys(root: Path) -> list[str] | None:
    repos = load_repos(root)
    return None if repos is None else list(repos)


def project_value(root: Path, key: str, default: str = "") -> str:
    p = root / "config" / "project.yaml"
    for line in p.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"^{re.escape(key)}:\s*([^#]*)", line)
        if m:
            return m.group(1).strip().strip("\"'") or default
    return default


TOPOLOGIES = {"nested", "sibling", "monorepo", "multi-repo"}   # multi-repo 为旧写法，等同 sibling


def topology(root: Path) -> str:
    return project_value(root, "topology", "nested")


# ---------------------------------------------------------------- lint

def ticket_issues(doc: Doc, ids: dict[str, Doc], *, require_complete: bool = False) -> list[str]:
    """校验新任务卡与所属 TRD 的关系。空模板可以 lint，执行前必须填写。"""
    issues = []
    for field_name in ("repos", "covers", "blocked_by"):
        if not isinstance(doc.meta.get(field_name), list):
            issues.append(f"{field_name} 必须使用列表")
    if "acceptance_blocked_by" in doc.meta and not isinstance(doc.meta["acceptance_blocked_by"], list):
        issues.append("acceptance_blocked_by 必须使用列表")
    repos = as_list(doc.meta.get("repos"))
    if not (require_complete or doc.refs or repos or doc.covers or doc.blockers):
        return issues
    trd = ids.get(doc.refs[0]) if len(doc.refs) == 1 else None
    if not trd or trd.type != "TRD":
        issues.append("任务必须在 refs 中关联一份 TRD")
    if not repos:
        issues.append("任务必须在 repos 中指定目标仓库")
    if not doc.covers:
        issues.append("任务必须在 covers 中列出覆盖的 TD")
    if trd and trd.type == "TRD":
        outside_repos = sorted(set(repos) - set(as_list(trd.meta.get("repos"))))
        outside_designs = sorted(set(doc.covers) - td_sections(trd).keys())
        if outside_repos:
            issues.append(f"仓库超出 {trd.id} 范围：{', '.join(outside_repos)}")
        if outside_designs:
            issues.append(f"设计项不属于 {trd.id}：{', '.join(outside_designs)}")
    for blocker in dict.fromkeys([*doc.blockers, *doc.acceptance_blockers]):
        dependency = ids.get(blocker)
        if not dependency:
            issues.append(f"阻塞任务 {blocker} 不存在")
        elif not dependency.ticket or dependency.refs != doc.refs:
            issues.append(f"阻塞任务 {blocker} 必须是同一 TRD 下的任务卡")
    if require_complete:
        sections = dict(h2_sections(doc.clean))
        if not sections.get("交付行为", "").strip():
            issues.append("任务必须写明交付行为")
        if not vibe_acceptance.current(doc) and not re.search(r"^\s*- \[[ xX]\][ \t]+\S", sections.get("验收标准", ""), re.M):
            issues.append("任务必须至少写一项可验证的验收标准")
    if "task_schema" in doc.meta and not vibe_acceptance.modern(doc):
        issues.append("不支持的 task_schema，新任务使用 3，旧版 2 仅供历史兼容")
    if require_complete and vibe_acceptance.modern(doc):
        issues.extend(vibe_acceptance.check(doc, "plan"))
    return issues


def ticket_cycles(docs: list[Doc]) -> list[tuple[Doc, list[str]]]:
    """按 TRD 检查依赖图，使有环的任务组不会影响其他 TRD。"""
    groups: dict[str, dict[str, Doc]] = {}
    for doc in docs:
        if doc.ticket and len(doc.refs) == 1:
            groups.setdefault(doc.refs[0], {})[doc.id] = doc
    cycles = []
    for group in groups.values():
        graph = {doc.id: [ref for ref in [*doc.blockers, *doc.acceptance_blockers] if ref in group] for doc in group.values()}
        try:
            TopologicalSorter(graph).prepare()
        except CycleError as exc:
            cycle = exc.args[1]
            cycles.append((group[cycle[0]], cycle))
    return cycles


def lint_doc(doc: Doc, all_ids: dict[str, Doc], root: Path) -> list[str]:
    rel = doc.path.relative_to(root)
    out = []

    def err(msg):
        out.append(f"{rel}: {doc.id}：{msg}" if doc.ticket else f"{rel}: {msg}")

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
    if doc.ticket:
        if doc.meta.get("id") != doc.id or doc.meta.get("type") != "TASK":
            err("任务小节的编号或类型与元数据不一致")
        trd_id = doc.path.name.removesuffix(TASK_LIST_SUFFIX)
        if doc.refs != [trd_id]:
            err(f"任务只能关联清单所属的 {trd_id}")
    elif not doc.path.name.startswith(doc.id):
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
    frozen = doc.status in FROZEN_STATUSES
    default_workflow = doc.default_workflow
    sections = DEFAULT_SECTIONS[doc.type] if default_workflow else REQUIRED_SECTIONS.get(key, [])
    if doc.ticket:
        sections = ["交付行为", "验收标准"]
        for msg in ticket_issues(doc, all_ids):
            err(msg)
    # 范围章的新旧标题适用于所有 TRD；默认轨道另兼容目标与验证章的改名。
    # 专项章节是否适用继续由内容评审核对，不要求历史文档批量改名。
    aliases = {"影响范围": "设计范围"} if doc.type == "TRD" else {}
    if doc.type == "TRD" and default_workflow:
        aliases.update({"现状分析": "现状与目标", "验证要点": "实施与验证"})
    for sec in sections:
        if frozen and doc.type == "PRD" and sec in PRD_NEW_SECTIONS:
            continue
        if not any(sec in t or (sec in aliases and aliases[sec] in t) for t in titles):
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
                ac_ref = f if default_workflow else f"{f}，P0"
                err(f"{f} 没有对应的验收标准 AC（格式：#### AC-001（{ac_ref}）：标题）")
        if not frozen:
            for msg in prd_quality_issues(doc):
                err(msg)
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
    locations: dict[str, list[Path]] = {}
    for d in docs:
        locations.setdefault(d.id, []).append(d.path.relative_to(root))
    for doc_id, paths in locations.items():
        if len(paths) > 1:
            names = "、".join(map(str, dict.fromkeys(paths)))
            issues.extend(f"{path}: ID {doc_id} 重复（{names}）" for path in dict.fromkeys(paths))
    ids = index(docs)
    for path in task_list_paths(root):
        meta, _ = parse_front_matter(path.read_text(encoding="utf-8"))
        verification = meta.get("verification")
        if verification not in VERIFICATION_STATUSES:
            issues.append(f"{path.relative_to(root)}: verification 必须为 Pending、Passed、Failed、Partial 或 Blocked")
        tasks = [doc for doc in docs if doc.path == path]
        if not tasks:
            issues.append(f"{path.relative_to(root)}: 任务文档必须包含至少一项任务")
        if verification in VERIFICATION_STATUSES[1:] and (not all(task.status == "Done" for task in tasks)
                                                        or not str(meta.get("verification_result", "")).strip()):
            issues.append(f"{path.relative_to(root)}: 仅在全部任务 Done 后登记整体验证及其结果")
    all_tds = {td for d in docs if d.type == "TRD" for td in td_sections(d)}
    for d in docs:
        issues.extend(lint_doc(d, ids, root))
        if not d.ticket:
            for c in d.covers:
                if c.startswith("TD-") and c not in all_tds:
                    issues.append(f"{d.path.relative_to(root)}: covers 中的设计项 {c} 不存在")
    for ticket, cycle in ticket_cycles(docs):
        issues.append(f"{ticket.path.relative_to(root)}: 任务依赖存在循环：{' → '.join(cycle)}")
    issues.extend(lint_repos(root))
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
        out += [f"## {prd.id} {prd.meta.get('title', '')}（{prd.status}）", ""]
        if prd.default_workflow:
            out += ["| 需求 | 设计项 | 任务 | 缺口 |", "|---|---|---|---|"]
            for fr, ln in _fr_links(prd, docs, ids).items():
                designs = ", ".join(ln["tds"])
                tasks = ", ".join(f"{t.id}({t.status})" for t in ln["tasks"])
                covered = {td for t in ln["tasks"] for td in t.covers}
                missing = [td for td in ln["tds"] if td not in covered]
                gap = "无设计" if not designs else ("无任务：" + ", ".join(missing) if missing else "—")
                out.append(f"| {fr} | {designs or '—'} | {tasks or '—'} | {gap} |")
            out.append("")
            continue
        out += ["| 需求 | 设计项 | 任务 | 用例 | 缺口 |", "|---|---|---|---|---|"]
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

def ticket_batch(root: Path, trd_id: str, docs: list[Doc], ids: dict[str, Doc]) -> tuple[list[Doc], list[str]]:
    """按 TRD 读取任务卡并检查整组是否可用于开发调度。"""
    trd = ids.get(trd_id)
    if not trd or trd.type != "TRD":
        return [], [f"{trd_id} 不是现有的 TRD"]
    fails = [f"{trd_id}：{issue}" for issue in gate(root, trd_id, ready=True)]
    path = task_list_path(root, trd_id)
    tickets = [doc for doc in docs if doc.ticket and doc.path == path]
    if not tickets:
        return [], [*fails, f"{trd_id} 尚无任务卡，请先运行 to-task"]
    fails.extend(issue for issue in lint(root) if issue.partition(": ")[0] == str(path.relative_to(root)))
    for doc in tickets:
        fails.extend(f"{doc.path.relative_to(root)}: {issue}" for issue in ticket_issues(doc, ids, require_complete=True))
    covered = {td for doc in tickets for td in doc.covers}
    for td in sorted(td_sections(trd).keys() - covered):
        fails.append(f"{td} 没有任务卡覆盖")
    return tickets, list(dict.fromkeys(fails))


def pending_blockers(doc: Doc, ids: dict[str, Doc]) -> list[str]:
    """区分实现依赖与验收结论依赖，调用方先校验依赖图。"""
    pending = [f"{ref} 尚未 Done" for ref in doc.blockers if ids[ref].status != "Done"]
    for ref in doc.acceptance_blockers:
        dependency = ids[ref]
        if dependency.status != "Done" or vibe_acceptance.summary(dependency) != "Passed":
            pending.append(f"{ref} 验收未通过")
        elif vibe_acceptance.check(dependency, "evidence", root=dependency.path.parent.parent):
            # 不只信任缓存状态；场景、证据或被测版本变化后不能继续放行。
            pending.append(f"{ref} 验收证据无效")
    return pending


def gate(root: Path, doc_id: str, *, ready: bool = False) -> list[str]:
    """检查文档能否送审或任务卡是否完整。ready 额外检查阶段就绪。"""
    docs = scan(root)
    try:
        doc = unique_doc(docs, doc_id)
    except VibeError as e:
        return [str(e)]
    ids = index(docs)
    if ready and doc.ticket and len(doc.refs) == 1:
        _, fails = ticket_batch(root, doc.refs[0], docs, ids)
        if doc.status not in ("Todo", "Doing"):
            fails.append(f"{doc.id} 当前状态为 {doc.status}，不能开始或继续实施")
        if not fails:
            fails.extend(f"前置任务 {reason}" for reason in pending_blockers(doc, ids))
            fails.extend(task_init_waits(root, doc, ids[doc.refs[0]]))
            if vibe_acceptance.current(doc):
                fails.extend(vibe_acceptance.check(doc, "plan", root=root))
        return fails
    fails = [i.split(": ", 1)[1] for i in lint(root) if i.startswith(str(doc.path.relative_to(root)) + ":")]
    if ready:
        if doc.ticket:
            return [*fails, "任务必须在 refs 中关联一份 TRD"]
        if doc.type not in DEFAULT_SECTIONS:
            return ["--ready 只支持 PRD、TRD 或新格式任务卡"]
        if doc.status != "Approved":
            fails.append(f"{doc_id} 状态为 {doc.status}，需先 Approved")

    for r in doc.refs:
        ref = ids.get(r)
        if ref and ref.type not in NON_APPROVABLE and ref.status != "Approved":
            fails.append(f"上游文档 {r} 状态为 {ref.status}，需先 Approved")
    for row in open_tbds(doc):
        fails.append(f"存在未关闭的待确认事项 {row[0]}：{row[1] if len(row) > 1 else ''}")

    if doc.type == "PRD" and doc.default_workflow and not fr_defs(doc):
        fails.append("PRD 至少需要一条带 FR 编号的需求及其验收标准")
    if doc.type == "TRD" and (doc.default_workflow or ready):
        prd_refs = [r for r in doc.refs if r in ids and ids[r].type == "PRD"]
        if len(prd_refs) != 1:
            fails.append("TRD 必须在 refs 中关联一份 PRD")
        repos = as_list(doc.meta.get("repos"))
        if not repos:
            fails.append("TRD 必须在 repos 中指定目标仓库")
        else:
            allowed_repos = {"hub"} if topology(root) == "monorepo" else {"hub", *(repo_keys(root) or [])}
            for repo in repos:
                if repo not in allowed_repos:
                    fails.append(f"目标仓库 {repo} 未登记（可选：{', '.join(sorted(allowed_repos))}）")

    if doc.type == "TRD" and not doc.lite:
        for prd_id in doc.refs:
            prd = ids.get(prd_id)
            if not prd or prd.type != "PRD":
                continue
            designs = [doc] if doc.default_workflow else [
                t for t in docs if t.type == "TRD" and prd_id in t.refs
            ]
            covered = {f for t in designs for frs in td_sections(t).values() for f in frs}
            for fr in fr_defs(prd):
                if fr not in covered:
                    fails.append(f"{prd_id}/{fr} 没有被任何设计项（TD）覆盖")
    if doc.type == "TRD":
        try:
            init_seeds(root, doc)
        except VibeError as e:
            fails.append(str(e))
    if doc.ticket:
        fails.extend(ticket_issues(doc, ids, require_complete=True))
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
    return list(dict.fromkeys(fails))


# ---------------------------------------------------------------- 审批 / 变更

def _get(root: Path, doc_id: str) -> Doc:
    return unique_doc(scan(root), doc_id)


def approve(root: Path, doc_id: str, by: str) -> None:
    doc = _get(root, doc_id)
    if doc.type in NON_APPROVABLE:
        raise VibeError(f"{doc.type} 不走审批流程，请直接流转状态")
    if not by.strip():
        raise VibeError("必须用 --by 指定审批人")
    fails = gate(root, doc_id)
    if fails:
        raise VibeError("门禁未通过，不能审批：\n  - " + "\n  - ".join(fails))
    _record_approval(doc, by)


def _record_approval(doc: Doc, by: str) -> None:
    """按现有文档格式保存审批结果。"""
    approvers = as_list(doc.meta.get("approvers")) + [f"{by.strip()}({today()})"]
    text = set_meta(doc.text, "status", "Approved")
    text = set_meta(text, "approvers", "[" + ", ".join(approvers) + "]")
    text = set_meta(text, "updated", today())
    doc.path.write_text(text, encoding="utf-8")


def review_info(root: Path, doc_id: str) -> tuple[Doc, str, str]:
    """检查可审批状态，返回配置的负责人和本次评审内容的指纹。"""
    doc = _get(root, doc_id)
    keys = {"PRD": "approver_G1", "TRD": "approver_G3"}
    if doc.type not in keys:
        raise VibeError("评审 Skill 仅支持 PRD 和 TRD")
    if doc.status not in ("Draft", "InReview"):
        raise VibeError(f"{doc.id} 当前状态为 {doc.status}，不能通过评审 Skill 审批")
    key = keys[doc.type]
    by = project_value(root, key)
    if not by or by in ("产品负责人", "技术负责人") or re.search(r"[,\[\]\r\n#]", by):
        raise VibeError(f"请在 config/project.yaml 的 {key} 填写实际审批人姓名或账号")
    fails = gate(root, doc_id)
    if fails:
        raise VibeError("门禁未通过，不能审批：\n  - " + "\n  - ".join(fails))

    # 把引用文档纳入评审范围，避免上游变化后沿用旧的确认。
    docs = index(scan(root))
    current = docs.get(doc_id)
    if current is None or current.text != doc.text:
        raise VibeError(f"{doc_id} 内容已变化，请重新评审")
    texts = [by, doc.text, *(docs[ref].text for ref in doc.refs if ref in docs)]
    snapshot = hashlib.sha256("\0".join(texts).encode("utf-8")).hexdigest()
    return doc, by, snapshot


def review_approve(root: Path, doc_id: str, by: str, snapshot: str) -> None:
    """登记 Skill 收到的人类确认，核对负责人和当时评审的内容。"""
    doc, expected_by, current_snapshot = review_info(root, doc_id)
    if by != expected_by:
        raise VibeError(f"{doc_id} 的审批人须为项目配置中的 {expected_by}")
    if snapshot != current_snapshot:
        raise VibeError(f"{doc_id} 或其引用文档已变化，请重新评审并确认")
    _record_approval(doc, by)


def _bump(version: str) -> str:
    m = re.fullmatch(r"(\d+)\.(\d+)", version or "1.0")
    return f"{m.group(1)}.{int(m.group(2)) + 1}" if m else "1.1"


def reopen_info(root: Path, doc_id: str, reason: str) -> tuple[Doc, str, str, str]:
    """绑定负责人、原文和变更原因，供主会话展示并取得本次 reopen 确认。"""
    doc = _get(root, doc_id)
    keys = {"PRD": "approver_G1", "TRD": "approver_G3"}
    if doc.type not in keys:
        raise VibeError("聊天 reopen 仅支持 PRD 和 TRD")
    if doc.status != "Approved":
        raise VibeError(f"{doc_id} 当前状态为 {doc.status}，只有 Approved 文档需要 reopen")
    key = keys[doc.type]
    by = project_value(root, key)
    if (not by or by in ("产品负责人", "技术负责人")
            or re.search(r"[,\[\]#|]", by) or any(ord(c) < 32 for c in by)):
        raise VibeError(f"请在 config/project.yaml 的 {key} 填写实际审批人姓名或账号")
    if not reason.strip() or "|" in reason or any(ord(c) < 32 for c in reason):
        raise VibeError("必须用 --reason 提供非空的单行变更原因，且不能包含表格分隔符或控制字符")
    version = str(doc.meta.get("version") or "未声明版本")
    if version != "未声明版本" and not re.fullmatch(r"\d+\.\d+", version):
        raise VibeError(f"{doc_id} 当前版本 {version} 无法递增，请先由人类核对版本格式")
    # reopen 用于修订已批准文档，不要求旧内容满足升级后的送审门禁。
    # 原因也进入指纹，避免沿用一次确认执行另一项变更。
    payload = ["review-reopen", by, version, reason, doc.text]
    snapshot = hashlib.sha256("\0".join(payload).encode("utf-8")).hexdigest()
    return doc, by, version, snapshot


def review_reopen(root: Path, doc_id: str, by: str, version: str, reason: str, snapshot: str) -> None:
    """登记当前聊天中的明确确认，验证内容未变化后重新打开文档。"""
    doc, expected_by, current_version, current_snapshot = reopen_info(root, doc_id, reason)
    if by != expected_by:
        raise VibeError(f"{doc_id} 的确认人须为项目配置中的 {expected_by}")
    if version != current_version:
        raise VibeError(f"{doc_id} 当前版本为 {current_version}，请重新展示并确认")
    if snapshot != current_snapshot:
        raise VibeError(f"{doc_id}、负责人或变更原因已变化，请重新展示并确认")
    _record_reopen(doc, reason, by=by, original_version=version)


def reopen(root: Path, doc_id: str, reason: str) -> None:
    """保留人类在终端重新打开已批准文档的原有入口。"""
    doc = _get(root, doc_id)
    if doc.status != "Approved":
        raise VibeError(f"{doc_id} 当前状态为 {doc.status}，只有 Approved 文档需要 reopen")
    if not reason.strip():
        raise VibeError("必须用 --reason 说明变更原因")
    _record_reopen(doc, reason)


def _record_reopen(doc: Doc, reason: str, *, by: str = "", original_version: str = "") -> None:
    """切回草稿并记录变更；聊天入口同时保留确认人和原版本。"""
    ver = _bump(str(doc.meta.get("version", "1.0")))
    text = set_meta(doc.text, "status", "Draft")
    text = set_meta(text, "version", ver)
    text = set_meta(text, "updated", today())
    confirmation = f"（确认人：{by}；原版本：{original_version}）" if by else ""
    row = f"| {today()} | {ver} | reopen：{reason.strip()}{confirmation} | 待评估下游影响 |"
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


@contextmanager
def task_write_lock(root: Path):
    """分配编号和回写共享清单时加项目级锁，避免并发命令覆盖记录。"""
    if os.name == "nt":
        import msvcrt

        path = root / ".vibe" / "cache" / "task-write.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a+b") as stream:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
            yield
        return

    import fcntl

    directory = root / "tasks"
    directory.mkdir(exist_ok=True)
    fd = os.open(directory, os.O_RDONLY)
    try:
        # 锁目录而不是任务文件，原子替换任务文件后锁仍然有效。
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def write_task_list(path: Path, text: str) -> None:
    """以完整文档替换原文件，中断时保留上一次写入的内容。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        if path.exists():
            temporary.chmod(path.stat().st_mode & 0o777)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def new_task(root: Path, title: str, refs, slug: str) -> Path:
    """在已批准 TRD 的任务文档末尾添加一项待补全的任务。"""
    if len(refs) != 1 or not re.fullmatch(TYPES["TRD"][1], refs[0]):
        raise VibeError("新任务需要用 --refs 指定一份 TRD")
    if slug or not title.strip() or len(title.splitlines()) != 1:
        raise VibeError("任务标题必须为一行非空文本，任务文档名由 TRD 编号决定")
    trd_id = refs[0]
    if fails := gate(root, trd_id, ready=True):
        raise VibeError("TRD 门禁未通过：\n  - " + "\n  - ".join(fails))
    id_re = TYPES["TASK"][1]
    nums = [int(doc.id.split("-")[1]) for doc in scan(root) if doc.ticket and re.fullmatch(id_re, doc.id)]
    doc_id = f"TASK-{max(nums, default=0) + 1:03d}"
    path = task_list_path(root, trd_id)
    if path.exists():
        text = path.read_text(encoding="utf-8")
        meta, _ = parse_front_matter(text)
        if meta.get("verification") not in VERIFICATION_STATUSES:
            raise VibeError(f"{path.name} 缺少有效的 verification 字段")
        text = set_meta(set_meta(text, "verification", "Pending"), "verification_result", '""')
    else:
        text = _template(root, "TASK-LIST").read_text(encoding="utf-8").replace("{{TRD}}", trd_id)
    entry = _template(root, "TASK").read_text(encoding="utf-8")
    entry = (entry.replace("{{ID}}", doc_id).replace("{{DATE}}", today())
             .replace("{{TITLE_VALUE}}", json.dumps(title, ensure_ascii=False)).replace("{{TITLE}}", title))
    write_task_list(path, text.rstrip() + "\n\n" + entry)
    return path


def new_doc(root: Path, doc_type: str, title: str, lite: bool = False, refs=(), slug: str = "") -> Path:
    doc_type = doc_type.upper()
    if doc_type not in TYPES:
        raise VibeError(f"未知文档类型 {doc_type}，可新建：{', '.join(CREATABLE_TYPES)}")
    if doc_type not in CREATABLE_TYPES:
        raise VibeError(f"{doc_type} 已停止新建，可选：{', '.join(CREATABLE_TYPES)}")
    if lite and doc_type not in ("PRD", "TRD"):
        raise VibeError("只有 PRD 与 TRD 有轻量模板（--lite）")
    if doc_type == "TASK":
        with task_write_lock(root):
            return new_task(root, title, refs, slug)
    folder, id_re = TYPES[doc_type]
    nums = [int(d.id.split("-")[1]) for d in scan(root) if d.type == doc_type and re.fullmatch(id_re, d.id)]
    num = f"{max(nums, default=0) + 1:03d}"
    doc_id = f"{doc_type}-{num}"
    tpl = _template(root, f"{doc_type}-lite" if lite else doc_type).read_text(encoding="utf-8")
    text = (tpl.replace("{{ID}}", doc_id).replace("{{TITLE}}", title)
            .replace("{{DATE}}", today()).replace("{{REFS}}", ", ".join(refs)).replace("{{NUM}}", num))
    name = f"{doc_id}-{slug}.md" if slug else f"{doc_id}.md"
    path = root / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def task_update(root: Path, task_id: str, state: str, result: str | None, commits: list[str]) -> None:
    """更新单个任务小节，保留同一文档内的其他任务及记录。"""
    task = _get(root, task_id)
    if task.task_span is None:
        raise VibeError(f"{task_id} 不是任务文档中的任务")
    if state in ("Doing", "Done") and not vibe_acceptance.current(task):
        raise VibeError("继续实施前须采用task_schema: 3的Markdown并明确按任务选择的验收计划；历史Done无需迁移")
    if state not in TASK_TRANSITIONS.get(task.status, ()):
        raise VibeError(f"{task_id} 不能从 {task.status} 转为 {state}")
    if state in ("Doing", "Done") and (fails := gate(root, task_id, ready=True)):
        raise VibeError(f"{task_id} 门禁未通过：\n  - " + "\n  - ".join(fails))
    if state in ("Done", "Blocked") and not (result and result.strip()):
        raise VibeError(f"标记 {state} 时必须用 --result 记录执行结果")
    repos = as_list(task.meta.get("repos"))
    recorded = {}
    for value in [*as_list(task.meta.get("commits")), *commits]:
        repo, _, sha = value.partition("=")
        if repo not in repos or not re.fullmatch(r"[0-9a-fA-F]{7,64}", sha):
            raise VibeError(f"{task_id} 提交记录必须为目标仓库=Git 提交号：{value}")
        if repo in recorded and recorded[repo] != sha:
            raise VibeError(f"{task_id} 已登记 {repo} 的提交 {recorded[repo]}")
        recorded[repo] = sha
    if state == "Done" and (fails := vibe_acceptance.check(task, "delivery", root=root)):
        raise VibeError(f"{task_id} 交付检查未通过：\n  - " + "\n  - ".join(fails))
    if state == "Done" and task.meta.get("task_kind") != "verification" and set(repos) - recorded.keys():
        raise VibeError(f"{task_id} 缺少提交号：{', '.join(sorted(set(repos) - recorded.keys()))}")
    entry = set_meta(set_meta(task.text, "status", state), "updated", today())
    if vibe_acceptance.modern(task):
        entry = set_meta(entry, "acceptance_status", vibe_acceptance.summary(task))
        if state == "Done":
            entry = vibe_acceptance.sync_checklist(task, entry)
    if result is not None:
        entry = set_meta(entry, "result", json.dumps(result.strip(), ensure_ascii=False))
    if recorded:
        entry = set_meta(entry, "commits", "[" + ", ".join(f"{repo}={sha}" for repo, sha in recorded.items()) + "]")
    start, end = task.task_span
    text = task.path.read_text(encoding="utf-8")
    if text[start:end] != task.text:
        raise VibeError(f"{task.path.name} 已变化，请重新读取后重试")
    write_task_list(task.path, text[:start] + entry + text[end:])


def task_check(root: Path, task_id: str, phase: str) -> Doc:
    """检查任务验收记录，绝不执行记录中的命令。"""
    task = _get(root, task_id)
    if not task.ticket:
        raise VibeError(f"{task_id} 不是任务")
    if fails := vibe_acceptance.check(task, phase, root=root):
        raise VibeError(f"{task_id} {phase} 检查未通过：\n  - " + "\n  - ".join(fails))
    return task


def task_acceptance(root: Path, task_id: str, result: str) -> str:
    """补跑验收后刷新汇总；保留实现状态与原业务提交。"""
    task = task_check(root, task_id, "evidence")
    if not result.strip():
        raise VibeError("验收更新必须记录非空结果")
    state = vibe_acceptance.summary(task)
    entry = set_meta(set_meta(task.text, "acceptance_status", state), "updated", today())
    entry = set_meta(entry, "acceptance_result", json.dumps(result.strip(), ensure_ascii=False))
    entry = vibe_acceptance.sync_checklist(task, entry)
    start, end = task.task_span
    text = task.path.read_text(encoding="utf-8")
    if text[start:end] != task.text:
        raise VibeError("任务文档已变化，请重新读取后重试")
    # 验收记录与整体验证失效在同一次原子写入完成，避免中断留下旧的 Passed。
    text = text[:start] + entry + text[end:]
    text = set_meta(set_meta(text, "verification", "Pending"), "verification_result", '\"\"')
    write_task_list(task.path, text)
    return state


def task_finish(root: Path, trd_id: str, state: str, result: str) -> None:
    """在全部任务完成后登记跨任务的整体验证结果。"""
    docs = scan(root)
    tasks, fails = ticket_batch(root, trd_id, docs, index(docs))
    if fails:
        raise VibeError("\n".join(fails))
    if any(task.status != "Done" for task in tasks) or not result.strip():
        raise VibeError("全部任务 Done 后才能登记整体验证，且 --result 必须说明结果")
    if state == "Passed":
        for task in tasks:
            if vibe_acceptance.modern(task):
                if issues := vibe_acceptance.check(task, "evidence", root=root):
                    raise VibeError(f"{task.id} 验收证据无效：" + "；".join(issues))
                if vibe_acceptance.summary(task) != "Passed":
                    raise VibeError(f"{task.id} 验收尚未全部通过，不能登记整体验证 Passed")
    path = tasks[0].path
    text = path.read_text(encoding="utf-8")
    meta, _ = parse_front_matter(text)
    if meta.get("verification") == "Passed":
        raise VibeError(f"{trd_id} 的整体验证已通过")
    text = set_meta(set_meta(text, "verification", state), "verification_result", json.dumps(result.strip(), ensure_ascii=False))
    write_task_list(path, text)


# ---------------------------------------------------------------- 状态

def status(root: Path, brief: bool = False) -> str:
    docs = scan(root)
    if not docs:
        return "【项目状态】尚无正式文档。使用 /write-prd <需求描述>（Codex 中为 $write-prd）开始。"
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
    for st, label in (("Doing", "进行中任务"), ("Blocked", "阻塞任务")):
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


# ---------------------------------------------------------------- 业务仓库（repos）

LOCK_FILE = "repos.lock"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def _git(path: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise VibeError(f"git {' '.join(args)} 失败（{path}）：{r.stderr.strip()}")
    return r.stdout.strip() if r.returncode == 0 else ""


def _rel(root: Path, path: Path) -> str:
    return os.path.relpath(path, Path(root).resolve())


def repo_targets(root: Path, keys=(), include_optional: bool = False) -> list[tuple[str, dict, Path]]:
    """按清单解析目标仓库：[(键, 配置, 本地绝对路径)]。"""
    if topology(root) == "monorepo":
        raise VibeError("topology 为 monorepo：代码在本仓库 apps/ 下，无需 repos 命令")
    repos = load_repos(root)
    if not repos:
        raise VibeError("config/repositories.yaml 不存在或未登记任何仓库")
    unknown = [k for k in keys if k not in repos]
    if unknown:
        raise VibeError(f"未登记的仓库：{', '.join(unknown)}（可选：{', '.join(repos)}）")
    out = []
    for key, cfg in repos.items():
        if keys and key not in keys:
            continue
        if not keys and not include_optional and cfg.get("optional") == "true":
            continue
        out.append((key, cfg, (root / cfg.get("local_path", f"repos/{key}")).resolve()))
    return out


def _is_repo(path: Path) -> bool:
    return (path / ".git").exists()


def init_seeds(root: Path, doc: Doc) -> list[ProjectSeed]:
    """解析 TRD 明确选中的空仓及其模板提交；其余仓库沿用迭代流程。"""
    selections = doc.meta.get("init_repos", [])
    if not isinstance(selections, list):
        raise VibeError("TRD 的 init_repos 必须是仓库名列表；兼容旧格式 仓库名@40位模板提交")
    if not selections:
        return []
    from vibe_init_project import InitError, ProjectSeed

    root = root.resolve()
    targets = {key: (cfg, path) for key, cfg, path in repo_targets(root, include_optional=True)}
    chosen = set()
    seeds = []
    for item in selections:
        key, separator, revision = item.partition("@")
        if not separator:
            revision = "source"
        elif revision != "source" and not SHA_RE.fullmatch(revision):
            raise VibeError(f"init_repos 的 {item} 应为 仓库名、仓库名@source 或旧格式 仓库名@40位模板提交")
        if key not in as_list(doc.meta.get("repos")) or key not in targets:
            raise VibeError(f"init_repos 的 {key} 必须是 repos 中已登记的独立仓库")
        if key in chosen:
            raise VibeError(f"init_repos 重复指定仓库 {key}")
        chosen.add(key)
        cfg, path = targets[key]
        if topology(root) == "nested" and path != root / "repos" / key:
            raise VibeError(f"{key} 在 nested 模式下应初始化到 repos/{key}")
        if path == root or path in root.parents or any(
            key != other and (path == p or path in p.parents or p in path.parents)
            for other, (_, p) in targets.items()
        ):
            raise VibeError(f"{key} 的初始化目录与控制面或其他业务仓库重叠：{path}")
        seed = ProjectSeed(key, cfg, path, revision)
        try:
            seed.validate()
        except InitError as e:
            raise VibeError(str(e)) from e
        seeds.append(seed)
    return seeds


def task_init_waits(root: Path, task: Doc, trd: Doc) -> list[str]:
    """任务只等待它实际用到的新建仓库；迭代仓库可独立开工。"""
    task_repos = as_list(task.meta.get("repos"))
    seeds = [seed for seed in init_seeds(root, trd) if seed.key in task_repos]
    if not seeds:
        return []
    from vibe_init_project import InitError, local_state

    waits = []
    for seed in seeds:
        try:
            if local_state(seed, trd.id) != "done":
                waits.append(f"{seed.key} 尚未初始化，请先执行 init-project {trd.id}")
        except (InitError, OSError) as e:
            waits.append(str(e))
    return waits


def _branch(path: Path) -> str:
    b = _git(path, "rev-parse", "--abbrev-ref", "HEAD", check=False)
    return "分离 HEAD" if b in ("HEAD", "") else b


def repos_sync(root: Path, keys=(), include_optional: bool = False) -> tuple[list[str], bool]:
    """克隆缺失仓库；已存在的 fetch 并在干净时按上游快进。从不切换分支、从不丢弃改动。"""
    lines, ok = [], True
    for key, cfg, path in repo_targets(root, keys, include_optional):
        rel = _rel(root, path)
        if not path.exists():
            url = cfg.get("url", "")
            if not url:
                lines.append(f"❌ {key}：{rel} 不存在，且清单中没有 url")
                ok = False
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            cmd = ["git", "clone", "--quiet"]
            if cfg.get("default_branch"):
                cmd += ["--branch", cfg["default_branch"]]
            r = subprocess.run(cmd + [url, str(path)], capture_output=True, text=True)
            if r.returncode != 0:
                lines.append(f"❌ {key}：克隆失败（{url}）：{r.stderr.strip()}")
                ok = False
            else:
                lines.append(f"✅ {key}：已克隆到 {rel}（{_branch(path)}）")
            continue
        if not _is_repo(path):
            lines.append(f"❌ {key}：{rel} 已存在但不是 git 仓库")
            ok = False
            continue
        fetched = subprocess.run(["git", "-C", str(path), "fetch", "--prune", "--quiet"],
                                 capture_output=True, text=True).returncode == 0
        note = "" if fetched else "（fetch 失败，可能无网络或无权限）"
        branch = _branch(path)
        if _git(path, "status", "--porcelain"):
            lines.append(f"⚠️  {key}：{branch} 有未提交改动，只做了 fetch，未更新{note}")
            continue
        upstream = _git(path, "rev-parse", "--abbrev-ref", "@{u}", check=False)
        if not upstream:
            lines.append(f"✅ {key}：{branch} 无上游分支，只做了 fetch{note}")
            continue
        r = subprocess.run(["git", "-C", str(path), "merge", "--ff-only", "--quiet", "@{u}"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            lines.append(f"⚠️  {key}：{branch} 与 {upstream} 已分叉，无法快进，请人工处理")
            ok = False
        else:
            lines.append(f"✅ {key}：{branch} 已更新到 {_git(path, 'rev-parse', '--short', 'HEAD')}{note}")
    return lines, ok


def repos_status(root: Path) -> str:
    rows = ["| 仓库 | 路径 | 分支 | 提交 | 未提交改动 | 相对上游 |", "|---|---|---|---|---|---|"]
    for key, cfg, path in repo_targets(root, include_optional=True):
        rel = _rel(root, path)
        if not _is_repo(path):
            mark = "（可选）" if cfg.get("optional") == "true" else ""
            rows.append(f"| {key} | {rel} | 未克隆{mark} | — | — | — |")
            continue
        dirty = len(_git(path, "status", "--porcelain").splitlines())
        ab = "无上游"
        if _git(path, "rev-parse", "--abbrev-ref", "@{u}", check=False):
            behind, ahead = _git(path, "rev-list", "--left-right", "--count", "@{u}...HEAD").split()
            ab = f"领先 {ahead} / 落后 {behind}"
        rows.append(f"| {key} | {rel} | {_branch(path)} | {_git(path, 'rev-parse', '--short', 'HEAD', check=False) or '空仓库'} "
                    f"| {dirty or '无'} | {ab} |")
    return "\n".join(rows)


def repos_lock(root: Path, release: str = "") -> Path:
    """把各仓库当前提交写入 repos.lock。要求：已克隆、工作区干净、提交已推送到远端。"""
    errors, entries = [], []
    for key, cfg, path in repo_targets(root, include_optional=True):
        if not _is_repo(path):
            if cfg.get("optional") != "true":
                errors.append(f"{key}：未克隆（先执行 repos sync）")
            continue
        if _git(path, "status", "--porcelain"):
            errors.append(f"{key}：有未提交改动，不能锁定")
            continue
        sha = _git(path, "rev-parse", "HEAD", check=False)
        if not sha:
            errors.append(f"{key}：仓库没有任何提交")
            continue
        subprocess.run(["git", "-C", str(path), "fetch", "--quiet"], capture_output=True)
        if not _git(path, "branch", "-r", "--contains", sha, check=False):
            errors.append(f"{key}：提交 {sha[:7]} 尚未推送到远端，锁定后别人无法还原")
            continue
        tag = _git(path, "describe", "--tags", "--exact-match", sha, check=False)
        entries.append(f"{key}: {sha}    # 分支 {_branch(path)}" + (f" · tag {tag}" if tag else ""))
    if errors:
        raise VibeError("无法锁定：\n  - " + "\n  - ".join(errors))
    if not entries:
        raise VibeError("没有可锁定的仓库")
    head = ["# 由 vibe.py repos lock 生成，请勿手改：记录本 hub 版本对应的各业务仓库提交",
            "# 还原：python3 scripts/vibe.py repos checkout",
            f"locked: {today()}"]
    if release:
        head.append(f"release: {release}")
    out = root / LOCK_FILE
    out.write_text("\n".join(head + entries) + "\n", encoding="utf-8")
    return out


def read_lock(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise VibeError(f"锁定文件不存在：{path}")
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([\w-]+):\s*([0-9a-f]{40})\b", line)
        if m:
            pins[m.group(1)] = m.group(2)
    if not pins:
        raise VibeError(f"锁定文件中没有任何仓库记录：{path}")
    return pins


def repos_checkout(root: Path, lock_path: Path | None = None) -> tuple[list[str], bool]:
    """按锁定文件把各仓库切到对应提交（分离 HEAD）。有未提交改动的仓库跳过。"""
    pins = read_lock(lock_path or root / LOCK_FILE)
    targets = {k: (cfg, p) for k, cfg, p in repo_targets(root, include_optional=True)}
    lines, ok = [], True
    for key, sha in pins.items():
        if key not in targets:
            lines.append(f"❌ {key}：锁定文件中的仓库不在清单中")
            ok = False
            continue
        cfg, path = targets[key]
        if not _is_repo(path):
            lines.append(f"❌ {key}：未克隆（先执行 repos sync）")
            ok = False
            continue
        if _git(path, "status", "--porcelain"):
            lines.append(f"⚠️  {key}：有未提交改动，已跳过")
            ok = False
            continue
        if not _git(path, "cat-file", "-t", sha, check=False):
            subprocess.run(["git", "-C", str(path), "fetch", "--quiet"], capture_output=True)
        r = subprocess.run(["git", "-C", str(path), "checkout", "--quiet", "--detach", sha],
                           capture_output=True, text=True)
        if r.returncode != 0:
            lines.append(f"❌ {key}：切换到 {sha[:7]} 失败：{r.stderr.strip()}")
            ok = False
        else:
            back = cfg.get("default_branch", "main")
            lines.append(f"✅ {key}：已切到 {sha[:7]}（分离 HEAD；回到开发分支：git -C {_rel(root, path)} switch {back}）")
    return lines, ok


def repo_name(url: str) -> str:
    """从仓库地址取仓库名：git@github.com:org/leave-web.git、https://.../leave-web → leave-web。"""
    m = re.search(r"([^/:]+?)(?:\.git)?/?$", url.strip())
    return m.group(1) if m else ""


def lint_repos(root: Path) -> list[str]:
    """拓扑与仓库清单的一致性；nested 拓扑下检查 hub 没有误跟踪业务仓库。"""
    topo = topology(root)
    if topo not in TOPOLOGIES:
        return [f"config/project.yaml: topology {topo} 无效（可选：nested / sibling / monorepo）"]
    if topo != "nested":
        return []
    issues = []
    for key, cfg in (load_repos(root) or {}).items():
        name = repo_name(cfg.get("url", ""))
        if name and name != key:
            issues.append(f"config/repositories.yaml: 键 {key} 应与仓库名 {name} 一致（repos/ 下按仓库名组织）")
        lp = cfg.get("local_path", f"repos/{key}").rstrip("/")
        if lp != f"repos/{key}":
            issues.append(f"config/repositories.yaml: {key}.local_path 为 {lp}，nested 拓扑下应为 repos/{key}（可删除该字段）")
    if _git(root, "rev-parse", "--is-inside-work-tree", check=False) == "true":
        tracked = [f for f in _git(root, "ls-files", "--", "repos", check=False).splitlines()
                   if f and f != "repos/README.md"]
        if tracked:
            issues.append(f"hub 误跟踪了业务仓库内容（应被 .gitignore 忽略）：{', '.join(tracked[:5])}")
        if not _git(root, "check-ignore", "repos/__probe__", check=False):
            issues.append(".gitignore 未忽略 repos/（应包含 /repos/* 与 !/repos/README.md）")
    return issues


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vibe.py", description="AI 研发协作框架工具")
    ap.add_argument("--root", help="项目根目录（含 config/project.yaml）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="按模板新建文档")
    p.add_argument("type", help=f"可新建类型：{', '.join(CREATABLE_TYPES)}")
    p.add_argument("--title", required=True)
    p.add_argument("--lite", action="store_true")
    p.add_argument("--refs", default="")
    p.add_argument("--slug", default="")
    sub.add_parser("lint", help="校验所有文档")
    p = sub.add_parser("gate", help="检查文档门禁")
    p.add_argument("id")
    p.add_argument("--ready", action="store_true", help="检查 PRD、TRD 或任务卡能否进入下一阶段")
    p = sub.add_parser("tickets", help="检查 TRD 的任务覆盖并列出可开工任务")
    p.add_argument("trd_id")
    p = sub.add_parser("task-update", help="更新任务状态并记录验证和提交")
    p.add_argument("task_id")
    p.add_argument("--status", required=True, choices=TASK_STATUSES)
    p.add_argument("--result")
    p.add_argument("--commit", action="append", default=[], metavar="REPO=HASH")
    p = sub.add_parser("task-check", help="检查按任务选择的验收计划、准备或交付证据，不执行测试命令")
    p.add_argument("task_id")
    p.add_argument("--phase", required=True, choices=("plan", "prepared", "delivery"))
    p = sub.add_parser("task-acceptance", help="补跑后更新验收状态，保持实现状态")
    p.add_argument("task_id")
    p.add_argument("--result", required=True)
    p = sub.add_parser("task-finish", help="登记 TRD 的整体验证结果")
    p.add_argument("trd_id")
    p.add_argument("--status", required=True, choices=VERIFICATION_STATUSES[1:])
    p.add_argument("--result", required=True)
    p = sub.add_parser("init-project", help="按已批准的 TRD 初始化独立业务空仓")
    p.add_argument("trd_id")
    p.add_argument("--check", action="store_true", help="检查配置、目标仓库及分支，不创建工程")
    p.add_argument("--source-dir", action="append", default=[], metavar="仓库名=路径",
                   help="提供本地示例或 AI 生成工程目录；每个新建仓库可指定一次")
    p = sub.add_parser("trace", help="生成需求追踪矩阵")
    p.add_argument("--write", action="store_true", help="写入 docs/traceability.md")
    p = sub.add_parser("status", help="项目状态")
    p.add_argument("--brief", action="store_true")
    p = sub.add_parser("approve", help="【仅人类】审批文档")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p = sub.add_parser("review-info", help="查看 PRD 或 TRD 的审批人和评审指纹")
    p.add_argument("id")
    p = sub.add_parser("review-approve", help="登记评审 Skill 收到的人类审批确认")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.add_argument("--snapshot", required=True)
    p = sub.add_parser("reopen-info", help="查看聊天 reopen 的负责人、版本和确认指纹")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p = sub.add_parser("review-reopen", help="登记负责人在聊天中明确确认的 reopen")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--snapshot", required=True)
    p = sub.add_parser("reopen", help="【仅人类】重新打开已批准文档")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p = sub.add_parser("repos", help="业务仓库：sync / status / lock / checkout")
    p.add_argument("action", choices=["sync", "status", "lock", "checkout"])
    p.add_argument("keys", nargs="*", help="仓库名（仅 sync 使用，默认全部非 optional 仓库）")
    p.add_argument("--all", action="store_true", help="sync 时包含 optional 仓库")
    p.add_argument("--release", default="", help="lock 时记录对应的 REL-ID")
    p.add_argument("--lock", default="", help="checkout 使用的锁定文件，默认 repos.lock")
    p = sub.add_parser("framework", help="框架版本：status / upgrade / adopt / init")
    p.add_argument("action", choices=["status", "upgrade", "adopt", "init"])
    p.add_argument("--to", default=None, help="upgrade 目标版本，默认最新")
    p.add_argument("--dry-run", action="store_true", help="upgrade 只输出报告，不改文件")
    p.add_argument("--version", default=None, help="adopt / init 的框架版本")
    p.add_argument("--source", default=None, help="框架源仓库地址（init 必填；adopt 无锁定文件时必填）")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "framework":
            return _framework_cmd(args)
        if vibe_acceptance is None:
            raise VibeError("缺少 scripts/vibe_acceptance.py，请完成框架初始化或升级后再执行业务命令")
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
            fails = gate(root, args.id, ready=args.ready)
            if fails:
                print(f"❌ {args.id} 门禁未通过：")
                for f in fails:
                    print(f"  - {f}")
                return 1
            if args.ready and args.id.startswith("TASK-"):
                print(f"✅ {args.id} 可以实施")
            elif args.ready:
                print(f"✅ {args.id} 已批准，可以进入下一阶段")
            elif args.id.startswith("TASK-"):
                print(f"✅ {args.id} 任务卡检查通过")
            else:
                print(f"✅ {args.id} 门禁检查通过，可提交人工审批：python3 scripts/vibe.py approve {args.id} --by <姓名>")
        elif args.cmd == "init-project":
            doc = _get(root, args.trd_id)
            if doc.type != "TRD":
                raise VibeError("init-project 需要已批准的 TRD 编号")
            fails = gate(root, doc.id, ready=True)
            if fails:
                raise VibeError("TRD 门禁未通过：\n  - " + "\n  - ".join(fails))
            seeds = init_seeds(root, doc)
            if not seeds:
                if args.source_dir:
                    raise VibeError("TRD 未指定新建仓库，不能使用 --source-dir")
                print(f"{doc.id} 未指定新建仓库，可按迭代流程继续")
            else:
                from vibe_init_project import InitError, init_projects

                try:
                    source_dirs = {}
                    for entry in args.source_dir:
                        key, separator, path = entry.partition("=")
                        if not separator or not key or not path:
                            raise VibeError(f"--source-dir 格式应为 仓库名=路径：{entry}")
                        if key in source_dirs:
                            raise VibeError(f"--source-dir 重复指定仓库：{key}")
                        source_path = Path(path)
                        source_dirs[key] = (root / source_path).resolve() if not source_path.is_absolute() else source_path.resolve()
                    init_projects(root, seeds, doc.id, args.check, source_dirs)
                except (InitError, OSError) as e:
                    raise VibeError(str(e)) from e
        elif args.cmd == "tickets":
            docs = scan(root)
            ids = index(docs)
            tickets, fails = ticket_batch(root, args.trd_id, docs, ids)
            if fails:
                print("\n".join(fails))
                return 1
            trd = ids[args.trd_id]
            waiting = {}
            for task in tickets:
                if task.status in ("Todo", "Doing"):
                    pending = pending_blockers(task, ids)
                    waiting[task.id] = [*pending, *task_init_waits(root, task, trd)]

            # 保留同类任务的文档顺序。优先续做进行中的任务。
            def order(task):
                if task.id in waiting and not waiting[task.id]:
                    return 0 if task.status == "Doing" else 1
                return 2

            for task in sorted(tickets, key=order):
                reasons = waiting.get(task.id, [])
                state = ""
                if task.id in waiting:
                    state = f"等待 {'，'.join(reasons)}" if reasons else ("可恢复" if task.status == "Doing" else "可开工")
                acceptance = f"验收 {vibe_acceptance.summary(task)}" if vibe_acceptance.modern(task) else "验收 Legacy"
                print(" ".join(filter(None, (task.id, task.status, state, str(task.meta['title']), acceptance))))
            meta, _ = parse_front_matter(tickets[0].path.read_text(encoding="utf-8"))
            print(f"整体验证 {meta['verification']}")
        elif args.cmd == "task-update":
            with task_write_lock(root):
                task_update(root, args.task_id, args.status, args.result, args.commit)
            print(f"{args.task_id} {args.status}")
        elif args.cmd == "task-check":
            task_check(root, args.task_id, args.phase)
            print(f"{args.task_id} {args.phase} 检查通过（记录结构及引用关系）")
        elif args.cmd == "task-acceptance":
            with task_write_lock(root):
                state = task_acceptance(root, args.task_id, args.result)
            print(f"{args.task_id} 验收 {state}")
        elif args.cmd == "task-finish":
            with task_write_lock(root):
                task_finish(root, args.trd_id, args.status, args.result)
            print(f"{args.trd_id} 整体验证 {args.status}")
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
        elif args.cmd == "review-info":
            doc, by, snapshot = review_info(root, args.id)
            print(f"文档 {doc.id} {doc.meta['title']}（版本 {doc.meta.get('version') or '未标注'}）")
            print(f"审批人 {by}")
            print(f"评审指纹 {snapshot}")
        elif args.cmd == "review-approve":
            review_approve(root, args.id, args.by, args.snapshot)
            print(f"✅ {args.id} 已批准（审批人：{args.by}）")
        elif args.cmd == "reopen-info":
            doc, by, version, snapshot = reopen_info(root, args.id, args.reason)
            print(f"文档 {doc.id} {doc.meta['title']}（版本 {version}）")
            print(f"确认人 {by}")
            print(f"变更原因 {args.reason}")
            print("重新打开后将变为 Draft 并递增版本；需评估下游影响并重新审批")
            print(f"确认指纹 {snapshot}")
        elif args.cmd == "review-reopen":
            review_reopen(root, args.id, args.by, args.version, args.reason, args.snapshot)
            print(f"↩️  {args.id} 已重新打开为 Draft（确认人：{args.by}，原版本：{args.version}），请评估下游影响")
        elif args.cmd == "reopen":
            reopen(root, args.id, args.reason)
            print(f"↩️  {args.id} 已重新打开为 Draft，请通知下游评估影响")
        elif args.cmd == "repos":
            if args.action == "sync":
                lines, ok = repos_sync(root, args.keys, args.all)
                print("\n".join(lines))
                return 0 if ok else 1
            if args.action == "status":
                print(repos_status(root))
            elif args.action == "lock":
                path = repos_lock(root, args.release)
                print(path.read_text(encoding="utf-8").rstrip())
                print(f"已写入 {path.relative_to(root)}，请随 hub 一起提交，并给 hub 打与发布对应的 tag")
            else:
                lines, ok = repos_checkout(root, Path(args.lock).resolve() if args.lock else None)
                print("\n".join(lines))
                return 0 if ok else 1
    except (VibeError, vibe_framework.FrameworkError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


def _framework_cmd(args) -> int:
    """framework 子命令：不要求 config/project.yaml（init / adopt 时项目可能尚未成形）。"""
    FE = vibe_framework.FrameworkError
    if args.root:
        root = Path(args.root).resolve()
    else:
        try:
            root = find_root(Path.cwd())
        except VibeError:
            root = Path.cwd().resolve()
    try:
        if args.action == "status":
            print(vibe_framework.status(root))
        elif args.action == "upgrade":
            print(vibe_framework.upgrade(root, to=args.to, dry_run=args.dry_run, verify=True))
        elif args.action == "init":
            if not args.source:
                raise FE("init 需要 --source 指定框架源仓库地址")
            files = vibe_framework.init(root, args.source, args.version)
            print(f"已初始化框架，写入 {len(files)} 个文件")
        else:
            url = args.source
            if not url:
                try:
                    url = vibe_framework.read_lock(root)["source"]
                except FE:
                    raise FE("无锁定文件时 adopt 需要 --source 指定框架源仓库地址") from None
            if not args.version:
                raise FE("adopt 需要 --version 指定当前项目对应的框架版本")
            diff = vibe_framework.adopt(root, url, args.version)
            print(f"已登记框架版本 {args.version}；与该版本不同的框架文件 {len(diff)} 个")
            for f in diff:
                print(f"  - {f}")
    except FE as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
