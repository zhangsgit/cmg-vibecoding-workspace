# 由 scripts/codex_sync.py 从 .claude/skills/init-workspace/scripts/bootstrap.py 生成，请勿手改
#!/usr/bin/env python3
"""独立启动入口：缓存固定发布版本，再调用该版本的工作区初始化脚本。仅用标准库。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

DEFAULT_SOURCE = "https://github.com/zhangsgit/cmg-vibecoding-workspace.git"
DEFAULT_VERSION = "1.4.1"


class BootstrapError(Exception):
    """可以直接报告给用户的启动错误。"""


def run(*args: str, cwd: Path | None = None) -> str:
    """执行参数数组并附带命令错误上下文，不经过 Shell。"""
    result = subprocess.run(list(args), cwd=cwd, text=True, capture_output=True)
    if result.returncode:
        raise BootstrapError(f"{args[0]} 执行失败：{result.stderr.strip()}")
    return result.stdout.strip()


def validate_source(value: str) -> str:
    """在任何 Git 网络操作前拒绝命令传输、选项和带凭证的 URL。"""
    if not value or value.startswith("-") or "::" in value or any(ord(c) < 32 for c in value):
        raise BootstrapError("框架源地址格式无效")
    if "://" in value:
        url = urlsplit(value)
        if url.scheme not in ("https", "http", "ssh", "git", "file"):
            raise BootstrapError("框架源协议不受支持")
        if url.password is not None or (url.scheme != "ssh" and url.username is not None):
            raise BootstrapError("框架源地址不能包含凭证，请通过 Git 提供认证")
        if url.query or url.fragment or (url.scheme != "file" and not url.hostname):
            raise BootstrapError("框架源地址格式无效")
    elif not re.fullmatch(r"(?:[^@/:\s]+@)?[^/:\s]+:[^:\s]+", value):
        path = Path(value).expanduser()
        if not path.is_dir():
            raise BootstrapError("框架源需要 Git 克隆地址或已有本地仓库路径")
        value = path.resolve().as_uri()
    return value


def check_environment() -> None:
    """复用当前 Python，实际执行 Git 检查，缺工具时仅报告，不自动安装。"""
    if sys.version_info < (3, 9):
        raise BootstrapError("需要 Python 3.9 或更高版本")
    if not shutil.which("git"):
        raise BootstrapError("缺少 Git，请安装后在当前聊天重试")
    run("git", "--version")


def check_target(target: Path) -> None:
    """下载前排除符号链接及无关内容，已有完整工作区留给版本脚本核对。"""
    if (target / ".vibe-initializing").exists():
        raise BootstrapError(f"工作区初始化未完成，请先检查目录内容：{target}")
    if target.is_symlink():
        raise BootstrapError(f"目标路径是符号链接：{target}")
    if not target.parent.is_dir():
        raise BootstrapError(f"目标目录的上级不存在：{target.parent}")
    if target.exists() and (not target.is_dir() or (any(target.iterdir()) and not (
            (target / ".vibe/framework.lock").is_file() and (target / ".git").exists()))):
        raise BootstrapError(f"目标路径已有内容或初始化未完成：{target}")


def acquire_source(source: str, version: str, cache_root: Path) -> Path:
    """按源地址与版本隔离 bare 缓存；独占锁防止并发，失败不发布半成品。"""
    key = hashlib.sha256(source.encode()).hexdigest()[:24]
    parent = cache_root / key
    parent.mkdir(parents=True, exist_ok=True)
    cache = parent / f"v{version}.git"
    lock = parent / f"v{version}.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise BootstrapError(f"该版本正在获取或上次被中断，请检查缓存锁后重试：{lock}") from None
    try:
        if cache.is_symlink():
            raise BootstrapError(f"缓存不能为符号链接：{cache}")
        if not cache.exists():
            with tempfile.TemporaryDirectory(prefix=".download-", dir=parent) as temp:
                stage = Path(temp) / "framework.git"
                run("git", "clone", "--bare", "--depth", "1", "--single-branch", "--branch",
                    f"v{version}", "--", source, str(stage))
                # --branch 同样接受分支名；必须额外确认确实取得了发布标签。
                run("git", "-C", str(stage), "rev-parse", "--verify", f"refs/tags/v{version}^{{commit}}")
                stage.rename(cache)
        if run("git", "-C", str(cache), "remote", "get-url", "origin") != source:
            raise BootstrapError(f"缓存来源与本次请求不符：{cache}")
        run("git", "-C", str(cache), "rev-parse", "--verify", f"refs/tags/v{version}^{{commit}}")
        return cache
    finally:
        lock.rmdir()


def main(argv: list[str] | None = None) -> int:
    """从任意目录调用，JSON 原样传给固定框架版本，透传创建结果与错误码。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--source", default=DEFAULT_SOURCE)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    parser.add_argument("--cache-dir", type=Path, default=Path(os.environ.get(
        "XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "vibecoding/framework")
    parser.add_argument("--check", action="store_true", help="仅检查环境、参数和目标，不下载或创建文件")
    args = parser.parse_args(argv)
    try:
        check_environment()
        source = validate_source(args.source)
        if not re.fullmatch(r"v?\d+\.\d+\.\d+", args.version):
            raise BootstrapError("必须指定确定的发布版本，例如 1.3.0，不能使用 HEAD 或 latest")
        version = args.version.removeprefix("v")
        path = args.target.expanduser()
        target = path.parent.resolve() / path.name
        check_target(target)
        if args.check:
            print(json.dumps({"status": "ready", "source": source, "version": version,
                              "path": str(target)}, ensure_ascii=False))
            return 0
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise BootstrapError("项目资料需要是 JSON 对象")
        cache = acquire_source(source, version, args.cache_dir.expanduser().resolve())
        # 每次从 bare 缓存创建干净的执行副本，缓存可离线复用，也不执行缓存工作树里的改动。
        with tempfile.TemporaryDirectory(prefix="vibe-bootstrap-") as temp:
            runtime = Path(temp) / "source"
            run("git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", "--", str(cache), str(runtime))
            run("git", "-C", str(runtime), "checkout", "--quiet", "--detach", f"refs/tags/v{version}")
            initializer = runtime / "scripts/vibe_init_workspace.py"
            if not initializer.is_file():
                raise BootstrapError(f"框架版本 {version} 缺少工作区初始化脚本")
            result = subprocess.run([sys.executable, "-B", str(initializer), str(target),
                                     "--source", source, "--version", version,
                                     "--prepared-source", str(cache)],
                                    input=json.dumps(data, ensure_ascii=False), text=True)
            return result.returncode
    except (BootstrapError, OSError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
