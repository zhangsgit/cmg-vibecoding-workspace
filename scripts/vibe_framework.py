#!/usr/bin/env python3
"""框架升级机制：清单解析、路径归属判定、受管区块处理（本模块部分为纯函数，不依赖 git）。仅用标准库。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


class FrameworkError(Exception):
    """框架升级过程中的可预期错误。"""


@dataclass
class Manifest:
    version: str
    owned: list[str] = field(default_factory=list)
    managed_blocks: list[str] = field(default_factory=list)
    seed: dict[str, str] = field(default_factory=dict)  # 目标路径 -> 框架源中的来源路径


def _strip_comment(line: str) -> str:
    """去掉行内 # 注释（# 位于行首或前面是空白时才算注释）。"""
    return re.sub(r"(^|\s)#.*$", "", line).rstrip()


def parse_manifest(text: str) -> Manifest:
    """解析框架清单：仅支持顶层标量、`- 列表项`、`  目标: 来源` 三种写法。"""
    m = Manifest(version="")
    section = None
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if not line.strip():
            continue
        stripped = line.strip()
        if not line[0].isspace() and not stripped.startswith("-"):
            key, _, val = stripped.partition(":")
            key, val = key.strip(), val.strip()
            if val:
                if key == "version":
                    m.version = val
                section = None
            else:
                section = key
            continue
        if section not in ("owned", "managed_blocks", "seed"):
            continue
        if stripped.startswith("-"):
            item = stripped[1:].strip()
            if section == "owned":
                m.owned.append(item)
            elif section == "managed_blocks":
                m.managed_blocks.append(item)
            else:
                m.seed[item] = item
        elif section == "seed":
            dst, _, src = stripped.partition(":")
            m.seed[dst.strip()] = src.strip()
    return m


def match(pattern: str, path: str) -> bool:
    """路径匹配：`**` 跨目录，`*` 不跨 `/`，其余按字面。"""
    regex = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            regex += ".*"
            i += 2
        elif pattern[i] == "*":
            regex += "[^/]*"
            i += 1
        else:
            regex += re.escape(pattern[i])
            i += 1
    return re.fullmatch(regex, path) is not None


def classify(m: Manifest, path: str) -> str:
    """返回 owned / managed / seed / project。优先级：managed > seed > standards/local/** > owned > project。"""
    if any(match(p, path) for p in m.managed_blocks):
        return "managed"
    if path in m.seed:
        return "seed"
    if match("standards/local/**", path):
        return "project"
    if any(match(p, path) for p in m.owned):
        return "owned"
    return "project"


def split_block(text: str) -> tuple[str, str, str] | None:
    """按 vibe:begin / vibe:end 标记切分，返回（区块前含开始行, 区块内容, 结束行起的剩余部分）。
    只识别关键字，不关心注释语法；无标记或标记不成对返回 None。"""
    lines = text.splitlines(keepends=True)
    begin = next((i for i, ln in enumerate(lines) if "vibe:begin" in ln), None)
    if begin is None:
        return None
    end = next((j for j in range(begin + 1, len(lines)) if "vibe:end" in lines[j]), None)
    if end is None:
        return None
    return "".join(lines[:begin + 1]), "".join(lines[begin + 1:end]), "".join(lines[end:])


def replace_block(text: str, inner: str) -> str:
    """替换受管区块内容，区块外保持不变；无区块时抛 FrameworkError。"""
    parts = split_block(text)
    if parts is None:
        raise FrameworkError("文件中没有成对的 vibe:begin / vibe:end 标记")
    head, _, tail = parts
    return head + inner + tail
