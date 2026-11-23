#!/usr/bin/env python3
"""框架升级机制：清单解析、路径归属判定、受管区块处理（本模块部分为纯函数，不依赖 git）。仅用标准库。"""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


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
            key, sep, val = stripped.partition(":")
            key, val = key.strip(), val.strip()
            if not sep:
                raise FrameworkError(f"清单中无法识别的行：{raw.strip()}")
            if val:
                if key == "version":
                    m.version = val
                section = None
            else:
                section = key
            continue
        if section not in ("owned", "managed_blocks", "seed"):
            raise FrameworkError(f"清单中无法识别的行：{raw.strip()}")
        if stripped.startswith("-"):
            item = stripped[1:].strip()
            if section == "owned":
                m.owned.append(item)
            elif section == "managed_blocks":
                m.managed_blocks.append(item)
            else:
                m.seed[item] = item
        elif section == "seed":
            dst, sep, src = stripped.partition(":")
            if not sep:
                raise FrameworkError(f"清单中无法识别的行：{raw.strip()}")
            m.seed[dst.strip()] = src.strip()
        else:
            raise FrameworkError(f"清单中无法识别的行：{raw.strip()}")
    if not m.version:
        raise FrameworkError("清单缺少 version")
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
    标记行：去掉前导空白后以 `<!--` 或 `#` 开头且含关键字；正文里提到关键字不算。无标记或不成对返回 None。"""
    def is_marker(line: str, word: str) -> bool:
        t = line.lstrip()
        return (t.startswith("<!--") or t.startswith("#")) and word in t

    lines = text.splitlines(keepends=True)
    begin = next((i for i, ln in enumerate(lines) if is_marker(ln, "vibe:begin")), None)
    if begin is None:
        return None
    end = next((j for j in range(begin + 1, len(lines)) if is_marker(lines[j], "vibe:end")), None)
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


CACHE_DIR = ".vibe/cache/framework.git"


def semver(v: str) -> tuple[int, int, int]:
    """把 `1.2.3` 解析为整数三元组；格式不合法抛 FrameworkError。"""
    mt = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", v.strip())
    if not mt:
        raise FrameworkError(f"版本号格式不合法：{v}")
    return int(mt.group(1)), int(mt.group(2)), int(mt.group(3))


def _git(cwd: Path, *args: str, binary: bool = False):
    """执行 git 命令，返回 stdout（文本或字节）；失败抛 FrameworkError。"""
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True)
    if r.returncode != 0:
        raise FrameworkError(f"git {' '.join(args)} 失败：{r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if binary else r.stdout.decode("utf-8")


class Source:
    """框架源：以项目内的 bare 缓存仓库按版本（`v*` tag）读取框架文件。构造时不访问网络。"""

    def __init__(self, root: Path, url: str):
        self.root = Path(root)
        self.url = url
        self.cache = self.root / CACHE_DIR

    def fetch(self) -> None:
        """缓存不存在则 clone --bare，存在则 fetch；失败抛 FrameworkError，clone 失败不留半成品。"""
        try:
            if self.cache.is_dir():
                _git(self.cache, "fetch", "--quiet", "--tags", "--force", "origin")
                return
            self.cache.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["git", "clone", "--bare", "--quiet", self.url, str(self.cache)],
                               capture_output=True)
            if r.returncode != 0:
                shutil.rmtree(self.cache, ignore_errors=True)
                raise FrameworkError(r.stderr.decode("utf-8", "replace").strip())
        except FrameworkError as e:
            raise FrameworkError(f"无法拉取框架源 {self.url}：{e}") from None

    def versions(self) -> list[str]:
        """所有 `v*` tag 去掉 v，按语义化版本升序；非语义化 tag 忽略。"""
        out = _git(self.cache, "tag", "--list", "v*")
        vs = []
        for t in out.split():
            try:
                semver(t[1:])
            except FrameworkError:
                continue
            vs.append(t[1:])
        return sorted(vs, key=semver)

    def commit(self, version: str) -> str:
        try:
            return _git(self.cache, "rev-parse", "--verify", "--quiet", f"v{version}^{{commit}}").strip()
        except FrameworkError:
            raise FrameworkError(f"框架源中没有版本 {version}") from None

    def files(self, version: str) -> list[str]:
        self.commit(version)
        out = _git(self.cache, "ls-tree", "-r", "-z", "--name-only", f"v{version}")  # -z 避免中文路径被转义
        return [p for p in out.split("\0") if p]

    def read(self, version: str, path: str) -> bytes | None:
        """读取某版本下的文件字节；不存在返回 None。"""
        self.commit(version)
        r = subprocess.run(["git", "-C", str(self.cache), "show", f"v{version}:{path}"], capture_output=True)
        return r.stdout if r.returncode == 0 else None

    def manifest(self, version: str) -> Manifest:
        """该版本有 framework.yaml 就用；否则回退到最新一个带清单的版本；都没有则抛错。"""
        raw = self.read(version, "framework.yaml")
        if raw is not None:
            return parse_manifest(raw.decode("utf-8"))
        for v in reversed(self.versions()):
            raw = self.read(v, "framework.yaml")
            if raw is not None:
                return parse_manifest(raw.decode("utf-8"))
        raise FrameworkError("框架源的任何版本都没有 framework.yaml")

    def changelog(self, after: str, upto: str) -> list[tuple[str, str, list[str]]]:
        """读取 upto 版本的 CHANGELOG.md，返回 after < 版本 <= upto 的 (版本, 小节名, 条目)。"""
        raw = self.read(upto, "CHANGELOG.md")
        if raw is None:
            return []
        lo, hi = semver(after), semver(upto)
        result: list[tuple[str, str, list[str]]] = []
        ver = section = None
        for line in raw.decode("utf-8").splitlines():
            mv = re.match(r"##\s*\[(\d+\.\d+\.\d+)\]", line)
            if mv:
                ver, section = mv.group(1), None
                continue
            ms = re.match(r"###\s*(.+?)\s*$", line)
            if ms and ver:
                section = ms.group(1)
                if lo < semver(ver) <= hi:
                    result.append((ver, section, []))
                continue
            if line.startswith("- ") and ver and section and lo < semver(ver) <= hi:
                result[-1][2].append(line[2:].strip())
        return result


LOCK = ".vibe/framework.lock"


def read_lock(root: Path) -> dict[str, str]:
    """读取锁定文件（简单 `key: value` 行）；不存在抛 FrameworkError。"""
    f = Path(root) / LOCK
    if not f.is_file():
        raise FrameworkError("未登记框架版本，请先执行 framework adopt 或 init")
    data: dict[str, str] = {}
    for line in f.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, val = line.partition(":")
        if sep:
            data[key.strip()] = val.strip()
    return data


def write_lock(root: Path, source: str, version: str, commit: str) -> Path:
    """写锁定文件，installed 为当天日期。"""
    f = Path(root) / LOCK
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("# 由 vibe.py framework 命令维护，请勿手改\n"
                 f"source: {source}\nversion: {version}\ncommit: {commit}\n"
                 f"installed: {date.today().isoformat()}\n", encoding="utf-8")
    return f


def local_changes(root: Path, src: Source, version: str) -> tuple[list[str], list[str]]:
    """以框架源该版本为基线，返回（本地改过的 owned 文件, 区块内容被改过的 managed 文件）。"""
    root = Path(root)
    m = src.manifest(version)
    owned: list[str] = []
    managed: list[str] = []
    for path in src.files(version):
        kind = classify(m, path)
        if kind not in ("owned", "managed"):
            continue
        base = src.read(version, path) or b""
        f = root / path
        local = f.read_bytes() if f.is_file() else None
        if kind == "owned":
            if local != base:
                owned.append(path)
            continue
        bparts = split_block(base.decode("utf-8", "replace"))
        if bparts is None:  # 基线无标记：按整文件比较
            if local != base:
                managed.append(path)
            continue
        lparts = split_block(local.decode("utf-8", "replace")) if local is not None else None
        if lparts is None or lparts[1] != bparts[1]:
            managed.append(path)
    return owned, managed


def init(root: Path, url: str, version: str | None) -> list[str]:
    """按清单把框架文件写入目录（owned、managed 整文件、seed 已存在则跳过），并写锁定文件。"""
    root = Path(root)
    if (root / LOCK).exists():
        raise FrameworkError("该目录已登记框架版本（.vibe/framework.lock 已存在），无需 init")
    src = Source(root, url)
    src.fetch()
    if version is None:
        vs = src.versions()
        if not vs:
            raise FrameworkError("框架源中没有任何版本（v* tag）")
        version = vs[-1]
    commit = src.commit(version)
    m = src.manifest(version)
    written: list[str] = []

    def put(target: str, content: bytes) -> None:
        f = root / target
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(content)
        written.append(target)

    for path in src.files(version):
        if classify(m, path) in ("owned", "managed"):
            put(path, src.read(version, path) or b"")
    for target, source in m.seed.items():
        if (root / target).exists():
            continue
        content = src.read(version, source)
        if content is None:
            raise FrameworkError(f"seed 来源文件在框架源 {version} 中不存在：{source}")
        put(target, content)
    write_lock(root, url, version, commit)
    return written


def adopt(root: Path, url: str, version: str) -> list[str]:
    """给已手工复制框架的项目补登记：只写锁定文件，返回与该版本不同的框架文件。"""
    root = Path(root)
    src = Source(root, url)
    src.fetch()
    commit = src.commit(version)
    owned, managed = local_changes(root, src, version)
    write_lock(root, url, version, commit)
    return owned + managed


def _short_source(url: str) -> str:
    """源地址缩写为 组织/仓库。"""
    tail = re.split(r"[/:]", url.rstrip("/"))[-2:]
    return "/".join(t[:-4] if t.endswith(".git") else t for t in tail if t)


def status(root: Path) -> str:
    """输出当前框架版本、可升级版本、本地改动；断网不失败。"""
    root = Path(root)
    lock = read_lock(root)
    url, version = lock["source"], lock["version"]
    src = Source(root, url)
    lines = [f"框架版本：{version}（源：{_short_source(url)}）"]
    fetch_err = None
    try:
        src.fetch()
    except FrameworkError as e:
        fetch_err = str(e)
    if fetch_err:
        lines.append(f"无法连接框架源：{fetch_err}")
    else:
        newer = [v for v in src.versions() if semver(v) > semver(version)]
        lines.append(f"可升级到：{'、'.join(newer)}" if newer else "可升级到：无（已是最新）")
    try:
        if not src.cache.is_dir():
            raise FrameworkError("没有框架源缓存")
        owned, managed = local_changes(root, src, version)
    except FrameworkError as e:
        lines.append(f"无法计算本地改动：{e}")
        return "\n".join(lines)
    lines.append("本地改过的框架文件（升级时需要合并）：" + ("" if owned else "无"))
    lines += [f"  - {p}" for p in owned]
    lines.append("受管区块被改过：" + ("" if managed else "无"))
    lines += [f"  - {p}" for p in managed]
    return "\n".join(lines)
