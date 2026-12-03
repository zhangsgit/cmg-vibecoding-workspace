#!/usr/bin/env python3
"""框架升级机制：清单解析、路径归属判定、受管区块处理（本模块部分为纯函数，不依赖 git）。仅用标准库。"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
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


# 项目层路径：无论清单怎么写都归项目（seed 目标除外），升级永不触碰
PROJECT_PATTERNS = ("docs/**", "tasks/**", "acceptance/**", "config/**", "repos.lock", "repos/**", ".vibe/**", "standards/local/**")
PROJECT_EXCEPTIONS = ("repos/README.md",)


def classify(m: Manifest, path: str) -> str:
    """返回 owned / managed / seed / project / source。source 只属于框架源，不分发。
    优先级：managed > seed > 项目层固定路径（PROJECT_PATTERNS，repos/README.md 除外）> owned > project。"""
    # 初始化入口只在框架源与用户级安装包中维护，项目内只分发研发 Skills。
    if any(path.startswith(prefix) for prefix in (
            ".claude/skills/init-workspace/", ".agents/skills/init-workspace/")):
        return "source"
    if any(match(p, path) for p in m.managed_blocks):
        return "managed"
    if path in m.seed:
        return "seed"
    if path not in PROJECT_EXCEPTIONS and any(match(p, path) for p in PROJECT_PATTERNS):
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
CACHE_IGNORE = ".vibe/cache/.gitignore"  # 内容 `*`：缓存目录自我忽略，不依赖项目 .gitignore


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
        """缓存不存在则 clone --bare，存在则先把 origin 指向当前源地址再 fetch；
        失败抛 FrameworkError，clone 失败不留半成品。缓存目录写入 `.gitignore`（`*`）自我忽略。"""
        try:
            if self.cache.is_dir():
                _git(self.cache, "remote", "set-url", "origin", self.url)
                _git(self.cache, "fetch", "--quiet", "--tags", "--force", "origin")
            else:
                self.cache.parent.mkdir(parents=True, exist_ok=True)
                r = subprocess.run(["git", "clone", "--bare", "--quiet", self.url, str(self.cache)],
                                   capture_output=True)
                if r.returncode != 0:
                    shutil.rmtree(self.cache, ignore_errors=True)
                    raise FrameworkError(r.stderr.decode("utf-8", "replace").strip())
        except FrameworkError as e:
            raise FrameworkError(f"无法拉取框架源 {self.url}：{e}") from None
        ignore = self.root / CACHE_IGNORE
        if not ignore.is_file():
            ignore.write_text("*\n", encoding="utf-8")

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

    def manifest(self, version: str, fallback: str | None = None) -> Manifest:
        """该版本有 framework.yaml 就用；否则用 fallback 版本的清单（升级时传目标版本）；
        未给 fallback 则回退到最新一个带清单的版本；都没有则抛错。"""
        raw = self.read(version, "framework.yaml")
        if raw is not None:
            return parse_manifest(raw.decode("utf-8"))
        if fallback is not None:
            raw = self.read(fallback, "framework.yaml")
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
    missing = [k for k in ("source", "version") if not data.get(k)]
    if missing:
        raise FrameworkError(f"锁定文件缺少字段 {'、'.join(missing)}：{LOCK}")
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


# ---------------------------------------------------------------- upgrade

ACTIONS = ("冲突", "合并", "保留并警告", "新增", "替换", "删除", "保留本地")  # 报告中的排列顺序
ACTION_TITLES = {
    "冲突": "冲突（已写入冲突标记，需人工解决）",
    "合并": "合并（本地改过且已自动合并，请重点评审）",
    "保留并警告": "保留并警告（本地有改动，未处理，请人工确认）",
    "新增": "新增",
    "替换": "替换（本地未改过，直接更新为上游）",
    "删除": "删除（上游已删除，本地未改过）",
    "保留本地": "保留本地（本地改过，上游未变）",
}
MIGRATION = "需人工迁移"


@dataclass
class Change:
    path: str
    action: str  # 取值见 ACTIONS
    note: str = ""
    content: bytes | None = field(default=None, repr=False, compare=False)  # 要写入的内容；删除 / 不写时为 None


def merge3(local: bytes, base: bytes, upstream: bytes, labels: tuple[str, str, str]) -> tuple[bytes, bool]:
    """用 git merge-file 三方合并，返回（结果, 是否有冲突）；任一侧不是 UTF-8 文本则返回（local, True）。"""
    try:
        for b in (local, base, upstream):
            b.decode("utf-8")
    except UnicodeDecodeError:
        return local, True
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, data in (("local", local), ("base", base), ("upstream", upstream)):
            p = Path(d) / name
            p.write_bytes(data)
            paths.append(str(p))
        r = subprocess.run(["git", "merge-file", "-p", "-L", labels[0], "-L", labels[1], "-L", labels[2], *paths],
                           capture_output=True)
    if r.returncode < 0 or r.returncode > 127:
        raise FrameworkError(f"git merge-file 失败：{r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout, r.returncode > 0


def _merged(local: bytes, base: bytes, upstream: bytes, labels) -> tuple[str, bytes, str]:
    result, conflict = merge3(local, base, upstream, labels)
    if not conflict:
        return "合并", result, ""
    if result == local:
        return "冲突", local, "二进制或非 UTF-8 文件，保留本地内容，需人工处理"
    return "冲突", result, ""


def _decide(local: bytes | None, base: bytes | None, upstream: bytes | None,
            labels: tuple[str, str, str]) -> tuple[str, bytes | None, str] | None:
    """按决策表比较三方内容（None 表示不存在），返回（action, 要写入的内容, 说明）；无需记录时返回 None。"""
    if base is None:
        if upstream is None or local == upstream:
            return None
        if local is None:
            return "新增", upstream, ""
        action, content, note = _merged(local, b"", upstream, labels)
        return action, content, note or "本地已有同名文件，按空基线合并"
    if upstream is None:
        if local is None:
            return None
        if local == base:
            return "删除", None, ""
        return "保留并警告", None, "上游已删除该文件，本地改过，未删除"
    if local == base:
        return None if upstream == base else ("替换", upstream, "")
    if upstream == base:
        return "保留本地", None, ""
    if local is None:
        return "保留并警告", None, "本地已删除该文件，上游有更新，未恢复"
    return _merged(local, base, upstream, labels)


def _decide_managed(path: str, local: bytes | None, base: bytes | None, upstream: bytes | None,
                    labels: tuple[str, str, str]) -> tuple[str, bytes | None, str] | None:
    """受管区块文件：基线有标记时只对区块内容套用决策表；基线无标记按整文件处理。"""
    bparts = split_block(base.decode("utf-8", "replace")) if base is not None else None
    if bparts is None:
        return _decide(local, base, upstream, labels)
    lparts = split_block(local.decode("utf-8", "replace")) if local is not None else None
    if lparts is None:
        raise FrameworkError(f"{path} 中找不到 vibe:begin / vibe:end 受管区块标记（基线版本有），"
                             "请先恢复标记再升级；未写入任何文件")
    if upstream is None:
        return "保留并警告", None, "上游已移除该受管文件，本地未动"
    uparts = split_block(upstream.decode("utf-8", "replace"))
    if uparts is None:
        return "保留并警告", None, "上游版本中该文件没有受管区块标记，本地未动"
    res = _decide(lparts[1].encode("utf-8"), bparts[1].encode("utf-8"), uparts[1].encode("utf-8"), labels)
    if res is None:
        return None
    action, inner, note = res
    content = None if inner is None else (lparts[0] + inner.decode("utf-8", "replace") + lparts[2]).encode("utf-8")
    return action, content, note


def _framework_paths(src: Source, version: str, m: Manifest) -> set[str]:
    return {p for p in src.files(version) if classify(m, p) in ("owned", "managed")}


def plan_upgrade(root: Path, src: Source, base: str, target: str) -> list[Change]:
    """计算从 base 升级到 target 的逐文件处理方案，不写任何文件；受管标记缺失等会中止的情况在此抛错。"""
    root = Path(root)
    mt = src.manifest(target)
    mb = src.manifest(base, fallback=target)  # 基线无清单时用目标版本的清单（而非最新版本）
    in_base = _framework_paths(src, base, mb)
    in_target = _framework_paths(src, target, mt)
    labels = ("本地", f"v{base}", f"v{target}")
    changes: list[Change] = []
    for path in sorted(in_base | in_target):
        if classify(mt, path) in ("seed", "project"):
            continue  # 新版本把它划给了 seed / 项目层（含源中已删除的情况）：不再由框架管理，不改也不删
        f = root / path
        local = f.read_bytes() if f.is_file() else None
        old = src.read(base, path) if path in in_base else None
        new = src.read(target, path) if path in in_target else None
        kind = classify(mt, path) if path in in_target else classify(mb, path)
        if kind == "managed":
            res = _decide_managed(path, local, old, new, labels)
        else:
            res = _decide(local, old, new, labels)
        if res is not None:
            changes.append(Change(path, res[0], res[2], res[1]))
    return changes


def _apply(root: Path, changes: list[Change]) -> None:
    for c in changes:
        f = root / c.path
        if c.action == "删除":
            f.unlink(missing_ok=True)
        elif c.content is not None:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(c.content)


def _ensure_clean(root: Path) -> None:
    out = _git(root, "status", "--porcelain", "--", ".", ":!.vibe/cache")
    if out.strip():
        raise FrameworkError("工作区有未提交的改动，请先提交或暂存后再升级：\n" + out.rstrip())


def _run_checks(root: Path) -> list[tuple[str, bool, str]]:
    """升级后自测：codex_sync（若存在）、单元测试、lint；返回（命令, 是否通过, 输出末尾）。"""
    cmds = []
    if (root / "scripts/codex_sync.py").is_file():
        cmds.append(["python3", "scripts/codex_sync.py"])
    cmds.append(["python3", "-m", "unittest", "discover", "tests"])
    cmds.append(["python3", "scripts/vibe.py", "lint"])
    results = []
    for cmd in cmds:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-10:])
        results.append((" ".join(cmd), r.returncode == 0, tail))
    return results


def _report_files(changes: list[Change]) -> list[str]:
    lines = ["## 文件变更"]
    if not changes:
        lines.append("无文件变更")
    for action in ACTIONS:
        group = [c for c in changes if c.action == action]
        if group:
            lines.append(f"### {ACTION_TITLES[action]}：{len(group)} 个")
            lines += [f"  - {c.path}" + (f"（{c.note}）" if c.note else "") for c in group]
    return lines


def _report_changelog(log: list[tuple[str, str, list[str]]]) -> list[str]:
    migration = [(v, items) for v, sec, items in log if sec == MIGRATION and items]
    other = [(v, sec, items) for v, sec, items in log if sec != MIGRATION and items]
    lines = [f"## {MIGRATION}"] + ([] if migration else ["无"])
    for v, items in migration:
        lines += [f"### {v}"] + [f"  - {it}" for it in items]
    lines += ["", "## 其他变更说明"] + ([] if other else ["无"])
    for v, sec, items in other:
        lines += [f"### {v} · {sec}"] + [f"  - {it}" for it in items]
    return lines


def _report_checks(checks: list[tuple[str, bool, str]]) -> list[str]:
    lines = ["## 自测与 lint"]
    for cmd, ok, tail in checks:
        lines.append(f"  - {'通过' if ok else '【失败】'} {cmd}")
        if not ok and tail:
            lines += [f"      {ln}" for ln in tail.splitlines()]
    if not all(ok for _, ok, _ in checks):
        lines.append("  【失败】有检查未通过：升级结果未回滚，请修复后再提交。")
    return lines


def _report_next(target: str, changes: list[Change], has_migration: bool, dry_run: bool) -> list[str]:
    steps = [f"建议在分支上提交本次升级：git switch -c chore/vibe-upgrade-{target}"]
    if dry_run:
        steps.append("确认无误后去掉 --dry-run 正式执行升级")
    conflicts = [c.path for c in changes if c.action == "冲突"]
    if conflicts:
        steps.append(f"解决冲突文件中的 <<<<<<< / >>>>>>> 标记：{'、'.join(conflicts)}")
    if has_migration:
        steps.append(f"按「{MIGRATION}」逐项完成迁移")
    steps.append("评审 git diff（重点看「合并」「冲突」文件）后提交，并发起 PR 由人评审合入")
    return ["## 下一步"] + [f"{i}. {s}" for i, s in enumerate(steps, 1)]


def _report(base: str, target: str, changes: list[Change], log: list[tuple[str, str, list[str]]],
            dry_run: bool, checks: list[tuple[str, bool, str]] | None) -> str:
    lines = [f"# 框架升级报告：{base} → {target}"]
    if dry_run:
        lines.append("（预演模式：未写入任何文件，也未更新锁定文件）")
    lines += [""] + _report_files(changes) + [""] + _report_changelog(log)
    if checks is not None:
        lines += [""] + _report_checks(checks)
    has_migration = any(sec == MIGRATION and items for _, sec, items in log)
    lines += [""] + _report_next(target, changes, has_migration, dry_run)
    return "\n".join(lines) + "\n"


def upgrade(root: Path, to: str | None = None, dry_run: bool = False, verify: bool = True) -> str:
    """把项目框架文件从锁定版本升级到 to（缺省最新）；返回报告文本。所有中止检查都在写文件之前完成。"""
    root = Path(root)
    lock = read_lock(root)
    url, base = lock["source"], lock["version"]
    _ensure_clean(root)
    src = Source(root, url)
    src.fetch()
    if to is None:
        vs = src.versions()
        if not vs:
            raise FrameworkError("框架源中没有任何版本（v* tag）")
        to = vs[-1]
    commit = src.commit(to)
    if semver(to) < semver(base):
        return f"不支持降级（当前 {base}，目标 {to}），未做任何改动。\n"
    if semver(to) == semver(base):
        return f"已是最新：当前框架版本 {base}，无需升级。\n"
    changes = plan_upgrade(root, src, base, to)
    log = src.changelog(base, to)
    if dry_run:
        return _report(base, to, changes, log, True, None)
    _apply(root, changes)
    checks = _run_checks(root) if verify else None
    write_lock(root, url, to, commit)
    return _report(base, to, changes, log, False, checks)
