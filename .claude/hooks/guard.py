#!/usr/bin/env python3
"""PreToolUse 门禁 hook：保证"审批权在人"。

拦截规则：
1. Agent 不得把任何文档的 status 改为 Approved，不得修改 approvers；
2. Agent 不得直接修改已 Approved 的文档（需人类执行 vibe.py reopen）；
3. Agent 不得执行 vibe.py approve / reopen，也不得用 shell 命令写入 "status: Approved"。

拦截时向 stderr 输出原因并以退出码 2 结束（Claude Code 会阻止该工具调用并把原因反馈给 Agent）。
只检查项目目录内的 .md 文件；项目外（如同级代码仓库）不受影响。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

APPROVE_CMD_RE = re.compile(r"vibe\.py['\"]?\s+(?:--root\s+\S+\s+)?(approve|reopen)\b")
APPROVED_TEXT_RE = re.compile(r"status:\s*Approved")
WRITE_CMD_RE = re.compile(r"sed\s+-i|perl\s+-\w*i|>|\btee\b|\bpython|\bawk\b|\bcp\b|\bmv\b")
EDIT_TOOLS = {"Edit", "MultiEdit", "Write"}

MSG_APPROVE = ("⛔ 审批权在人：Agent 不能把文档改为 Approved 或修改 approvers。"
               "请把文档状态改为 InReview，并提示人类执行：python3 scripts/vibe.py approve <ID> --by <姓名>")
MSG_APPROVED_DOC = ("⛔ {name} 已是 Approved 状态，禁止直接修改。请向人类说明变更理由，"
                    "由人类执行：python3 scripts/vibe.py reopen <ID> --reason \"...\" 后再修改。")
MSG_CMD = "⛔ vibe.py approve / reopen 以及写入 \"status: Approved\" 的命令只能由人类在终端执行。"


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


def check(event: dict, project_dir: Path) -> str | None:
    tool = event.get("tool_name", "")
    ti = event.get("tool_input") or {}

    if tool == "Bash":
        cmd = ti.get("command", "")
        if APPROVE_CMD_RE.search(cmd) or (APPROVED_TEXT_RE.search(cmd) and WRITE_CMD_RE.search(cmd)):
            return MSG_CMD
        return None

    if tool not in EDIT_TOOLS:
        return None
    raw = ti.get("file_path", "")
    if not raw.endswith(".md"):
        return None
    project = Path(project_dir).resolve()
    path = Path(raw)
    path = (path if path.is_absolute() else project / path).resolve()
    try:
        path.relative_to(project)
    except ValueError:
        return None

    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    old_meta = _meta(old)
    if old_meta.get("status") == "Approved":
        return MSG_APPROVED_DOC.format(name=path.name)
    new_meta = _meta(_apply_edits(old, tool, ti))
    if new_meta.get("status") == "Approved":
        return MSG_APPROVE
    if new_meta.get("approvers", "[]") != old_meta.get("approvers", "[]"):
        return MSG_APPROVE
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())
    reason = check(event, project)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
