#!/usr/bin/env python3
"""PreToolUse 门禁 hook：保证"审批权在人"。

拦截规则：
1. Agent 不得把任何文档的 status 改为 Approved，不得修改 approvers；
2. Agent 不得直接修改已 Approved 的文档（需通过终端 reopen 或聊天确认入口重新打开）；
3. Agent 不得执行 vibe.py approve / reopen，也不得用 shell 命令写入 "status: Approved"。

拦截时向 stderr 输出原因并以退出码 2 结束（Claude Code 与 Codex 都会阻止该工具调用并把原因反馈给 Agent）。
只检查项目目录内的 .md 文件；项目外（sibling 拓扑的同级代码仓库）与 repos/ 下的业务仓库（nested 拓扑）不受影响。

同时适配两种工具：
- Claude Code：Edit / MultiEdit / Write（tool_input.file_path）与 Bash；
- Codex：apply_patch（tool_input.command 为补丁文本，tool_name 可能是 apply_patch / Edit / Write）与 Bash。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

APPROVE_CMD_RE = re.compile(r"vibe\.py['\"]?\s+(?:--root\s+\S+\s+)?(approve|reopen)(?![\w-])")
APPROVED_TEXT_RE = re.compile(r"status:\s*Approved")
WRITE_CMD_RE = re.compile(r"sed\s+-i|perl\s+-\w*i|>|\btee\b|\bpython|\bawk\b|\bcp\b|\bmv\b")
EDIT_TOOLS = {"Edit", "MultiEdit", "Write"}
PATCH_TOOLS = {"apply_patch", "Edit", "Write"}
PATCH_FILE_RE = re.compile(r"^\*\*\* (Add|Update|Delete) File: (.+?)\s*$")
PATCH_MOVE_RE = re.compile(r"^\*\*\* Move to: (.+?)\s*$")

MSG_APPROVE = ("⛔ 审批权在人：Agent 不能把文档改为 Approved 或修改 approvers。"
               "请把文档状态改为 InReview，并提示人类执行：python3 scripts/vibe.py approve <ID> --by <姓名>")
MSG_APPROVED_DOC = ("⛔ {name} 已是 Approved 状态，禁止直接修改。请向人类说明变更理由，"
                    "由人类执行：python3 scripts/vibe.py reopen <ID> --reason \"...\"，或按文档通用规范取得聊天确认并通过 review-reopen 重新打开后再修改。")
MSG_CMD = "⛔ vibe.py approve / reopen 以及写入 \"status: Approved\" 的命令只能由人类在终端执行；聊天确认须使用专用的 review-approve / review-reopen 入口。"


def _meta(text: str) -> dict:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    meta = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            meta[k.strip()] = v.split(" #", 1)[0].strip()
    return meta


def _apply_edits(old: str, tool: str, ti: dict) -> str:
    if tool == "Write":
        return ti.get("content", "")
    edits = ti.get("edits") if tool == "MultiEdit" else [ti]
    text = old
    for e in edits or []:
        o, n = e.get("old_string", ""), e.get("new_string", "")
        if not o:
            continue
        text = text.replace(o, n) if e.get("replace_all") else text.replace(o, n, 1)
    return text


def _project_md(raw: str, project: Path) -> Path | None:
    """返回项目内 .md 文件的绝对路径；项目外或非 .md 返回 None。"""
    if not raw.endswith(".md"):
        return None
    path = Path(raw)
    path = (path if path.is_absolute() else project / path).resolve()
    try:
        rel = path.relative_to(project)
    except ValueError:
        return None
    if rel.parts and rel.parts[0] == "repos":   # 业务仓库有自己的规则，不受 hub 审批约束
        return None
    return path


def _compare(path: Path, old: str, new: str) -> str | None:
    old_meta = _meta(old)
    if old_meta.get("status") == "Approved":
        return MSG_APPROVED_DOC.format(name=path.name)
    new_meta = _meta(new)
    if new_meta.get("status") == "Approved":
        return MSG_APPROVE
    if new_meta.get("approvers", "[]") != old_meta.get("approvers", "[]"):
        return MSG_APPROVE
    return None


def _parse_patch(patch: str) -> list[dict]:
    """解析 Codex apply_patch 补丁：返回 [{op, path, move_to, hunks:[(old_lines, new_lines)], added:[...] }]。"""
    files: list[dict] = []
    cur = None
    for line in patch.splitlines():
        m = PATCH_FILE_RE.match(line)
        if m:
            cur = {"op": m.group(1), "path": m.group(2), "move_to": None, "hunks": [], "added": []}
            files.append(cur)
            continue
        if cur is None or line.startswith("*** End"):
            continue
        mv = PATCH_MOVE_RE.match(line)
        if mv:
            cur["move_to"] = mv.group(1)
            continue
        if cur["op"] == "Add":
            if line.startswith("+"):
                cur["added"].append(line[1:])
            continue
        if line.startswith("@@") or not cur["hunks"]:
            cur["hunks"].append(([], []))
            if line.startswith("@@"):
                continue
        old_l, new_l = cur["hunks"][-1]
        if line.startswith("-"):
            old_l.append(line[1:])
        elif line.startswith("+"):
            new_l.append(line[1:])
        else:
            ctx = line[1:] if line.startswith(" ") else line
            old_l.append(ctx)
            new_l.append(ctx)
    return files


def _apply_hunks(old: str, hunks: list) -> str | None:
    """按顺序应用补丁块；任一块定位失败返回 None。"""
    text = old
    for old_l, new_l in hunks:
        if not old_l and not new_l:
            continue
        o, n = "\n".join(old_l), "\n".join(new_l)
        if o and o not in text:
            return None
        text = text.replace(o, n, 1) if o else text + n
    return text


def _check_patch(patch: str, project: Path) -> str | None:
    for f in _parse_patch(patch):
        targets = [f["path"]] + ([f["move_to"]] if f["move_to"] else [])
        for raw in targets[1:]:
            dest = _project_md(raw, project)
            if dest and dest.is_file() and _meta(dest.read_text(encoding="utf-8")).get("status") == "Approved":
                return MSG_APPROVED_DOC.format(name=dest.name)
        path = _project_md(f["path"], project)
        if path is None:
            continue
        old = path.read_text(encoding="utf-8") if path.is_file() else ""
        if f["op"] == "Delete":
            if _meta(old).get("status") == "Approved":
                return MSG_APPROVED_DOC.format(name=path.name)
            continue
        if f["op"] == "Add":
            new = "\n".join(f["added"]) + "\n"
        else:
            new = _apply_hunks(old, f["hunks"])
            if new is None:  # 无法还原：退化为逐行检查
                if _meta(old).get("status") == "Approved":
                    return MSG_APPROVED_DOC.format(name=path.name)
                for _, new_l in f["hunks"]:
                    if any(re.match(r"\s*(status:\s*Approved|approvers:)", x) for x in new_l):
                        return MSG_APPROVE
                continue
        reason = _compare(path, old, new)
        if reason:
            return reason
    return None


def check(event: dict, project_dir: Path) -> str | None:
    tool = event.get("tool_name", "")
    ti = event.get("tool_input") or {}
    project = Path(project_dir).resolve()

    if tool == "Bash":
        cmd = ti.get("command", "")
        if "*** Begin Patch" in cmd:  # 通过 shell 调用 apply_patch
            reason = _check_patch(cmd, project)
            if reason:
                return reason
        if APPROVE_CMD_RE.search(cmd) or (APPROVED_TEXT_RE.search(cmd) and WRITE_CMD_RE.search(cmd)):
            return MSG_CMD
        return None

    # Codex apply_patch：补丁文本在 tool_input.command（或 input / patch）
    patch = ti.get("command") or ti.get("input") or ti.get("patch")
    if tool in PATCH_TOOLS and isinstance(patch, str) and "*** Begin Patch" in patch:
        return _check_patch(patch, project)

    if tool not in EDIT_TOOLS:
        return None
    path = _project_md(ti.get("file_path", ""), project)
    if path is None:
        return None
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    return _compare(path, old, _apply_edits(old, tool, ti))


def find_project(start: Path) -> Path:
    """从 start 向上查找含 config/project.yaml 的控制面根目录；找不到返回 start。"""
    start = start.resolve()
    for d in [start, *start.parents]:
        if (d / "config" / "project.yaml").is_file():
            return d
    return start


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    project = Path(env_dir) if env_dir else find_project(Path(event.get("cwd") or os.getcwd()))
    reason = check(event, project)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
