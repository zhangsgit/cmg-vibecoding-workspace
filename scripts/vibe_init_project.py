"""用固定版本的 Git 模板为下游项目初始化独立业务仓库。"""

from __future__ import annotations

import hashlib
import io
import re
import shlex
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath

from vibe_git import commit


class InitError(Exception):
    """工程初始化条件不满足。"""


@dataclass(frozen=True)
class ProjectSeed:
    """一份已确认的模板版本及对应的目标仓库配置。"""

    key: str
    config: dict[str, str]
    target: Path
    revision: str
    source_digest: str = ""

    @property
    def name(self) -> str:
        return self.config.get("project_name", self.key)

    @property
    def branch(self) -> str:
        return self.config.get("default_branch", "main")

    def command_args(self, field: str) -> list[str]:
        """把仓库配置中的命令解析成参数列表，由系统直接执行。"""
        try:
            return shlex.split(self.config.get(field, ""))
        except ValueError as e:
            raise InitError(f"{self.key} 的 {field} 格式错误：{e}") from e

    def validate(self) -> None:
        """检查生成工程所需的静态配置，供 TRD 门禁复用。"""
        for field in ("url", "stack", "build_command"):
            if not self.config.get(field):
                raise InitError(f"{self.key} 缺少仓库配置 {field}")
        if self.revision != "source":
            if not self.config.get("template_url"):
                raise InitError(f"{self.key} 缺少仓库配置 template_url")
            if self.config["template_url"] == self.config["url"]:
                raise InitError(f"{self.key} 的模板仓库和目标仓库应使用不同地址")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", self.name):
            raise InitError(f"{self.key} 的 project_name 应使用小写字母、数字和短横线")
        package = self.config.get("java_package", "")
        if package and not re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*", package):
            raise InitError(f"{self.key} 的 java_package 不是有效的小写包名")
        if not self.command_args("build_command"):
            raise InitError(f"{self.key} 的 build_command 为空")
        self.command_args("install_command")


def _git(cwd: Path, *args: str, label: str, allow_failure: bool = False) -> bytes:
    result = (commit(cwd, *args[1:]) if args and args[0] == "commit"
              else subprocess.run(["git", *args], cwd=cwd, capture_output=True))
    if result.returncode and not allow_failure:
        raise InitError(f"{label}失败：{result.stderr.decode(errors='replace').strip()}")
    return result.stdout if result.returncode == 0 else b""


def _remote_empty(root: Path, seed: ProjectSeed) -> None:
    if _git(root, "ls-remote", "--refs", "--", seed.config["url"], label=f"检查 {seed.key} 远程仓库"):
        raise InitError(f"{seed.key} 远程仓库已有 Git 引用，请走已有项目迭代流程")


def _signature(seed: ProjectSeed, trd_id: str) -> bytes:
    if seed.revision == "source":
        digest = getattr(seed, "source_digest", "")
        if digest:
            return (f"Refs: {trd_id}\nInit-Repo: {seed.key}\n"
                    f"Init-Source-SHA256: {digest}").encode()
    return f"Refs: {trd_id}\nInit-Repo: {seed.key}\nTemplate-Commit: {seed.revision}".encode()


def local_state(seed: ProjectSeed, trd_id: str) -> str:
    """区分缺失、空 Git 工作区和已由本 TRD 初始化的本地仓库。"""
    path = seed.target
    if not path.exists():
        return "missing"
    if not (path / ".git").exists():
        raise InitError(f"{seed.key} 目标目录已存在且并非 Git 工作区：{path}")
    origin = _git(path, "config", "--get", "remote.origin.url", label=f"检查 {seed.key} 的 origin").decode().strip()
    if origin != seed.config["url"]:
        raise InitError(f"{seed.key} 本地 origin 与仓库配置不一致：{path}")
    head = _git(path, "rev-parse", "--verify", "HEAD", allow_failure=True, label="检查 HEAD").strip()
    if head:
        roots = _git(path, "rev-list", "--max-parents=0", "HEAD", label="查找首次提交").splitlines()
        if len(roots) == 1:
            message = _git(path, "show", "-s", "--format=%B", roots[0].decode(), label="检查首次提交")
            if message.rstrip().endswith(_signature(seed, trd_id)):
                return "done"
            if seed.revision == "source" and re.search(
                rb"Refs: " + re.escape(trd_id.encode()) + rb"\nInit-Repo: "
                + re.escape(seed.key.encode()) + rb"\nInit-Source-SHA256: [a-f0-9]{64}$",
                message.rstrip(),
            ):
                return "done"
    refs = _git(path, "for-each-ref", "--format=%(refname)", label="检查本地引用")
    staged = _git(path, "ls-files", "-z", label="检查本地暂存区")
    if head or refs or staged or any(item.name != ".git" for item in path.iterdir()):
        raise InitError(f"{seed.key} 本地已有提交、引用或文件，请走迭代流程或检查本地目录：{path}")
    return "empty"


def _render(source: Path, destination: Path, seed: ProjectSeed) -> None:
    entries = _git(source, "ls-tree", "-r", "-z", seed.revision, label="读取模板文件").split(b"\0")
    if any(entry.startswith(b"160000 ") for entry in entries):
        raise InitError(f"{seed.key} 模板包含 Git 子模块")
    archive = _git(source, "archive", "--format=tar", seed.revision, label=f"导出 {seed.key} 模板版本")
    package = seed.config.get("java_package", "")
    replacements = {
        "__PROJECT_NAME__": seed.name,
        "__JAVA_PACKAGE__": package,
        "__JAVA_PACKAGE_PATH__": package.replace(".", "/"),
    }

    def substitute(text: str) -> str:
        for token, value in replacements.items():
            if token in text:
                if not value:
                    raise InitError(f"{seed.key} 模板使用 {token}，请配置 java_package")
                text = text.replace(token, value)
        return text

    # Git 归档仅包含指定提交的跟踪文件。逐项写入，避免链接和归档路径跳出目标。
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        for member in tar:
            if member.isdir():
                continue
            path = PurePosixPath(substitute(member.name))
            if (not member.isfile() or path.is_absolute() or "\\" in str(path)
                    or any(part == ".." or part.casefold() == ".git" for part in path.parts)):
                raise InitError(f"{seed.key} 模板含不支持的文件或路径：{member.name}")
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(member) as stream:
                content = stream.read()
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                pass
            else:
                content = substitute(text).encode("utf-8")
            with target.open("xb") as stream:
                stream.write(content)
            target.chmod(0o755 if member.mode & 0o111 else 0o644)


def _local_source_files(source: Path) -> list[Path]:
    """列出本地示例或 AI 生成目录中的普通文件，拒绝链接和特殊文件。"""
    if source.is_symlink():
        raise InitError(f"工程源不能是符号链接：{source}")
    if not source.is_dir():
        raise InitError(f"{source} 不是可用的工程源目录")
    files = []
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if ".git" in relative.parts:
            continue
        if path.is_symlink():
            raise InitError(f"工程源包含符号链接：{relative}")
        if path.is_file():
            files.append(path)
        elif not path.is_dir():
            raise InitError(f"工程源包含不支持的特殊文件：{relative}")
    return files


def _source_digest(source: Path) -> str:
    """为本地工程源生成稳定摘要，写入首次提交以便追溯。"""
    digest = hashlib.sha256()
    for path in _local_source_files(source):
        relative = path.relative_to(source).as_posix().encode("utf-8")
        mode = b"x" if path.stat().st_mode & 0o111 else b"-"
        digest.update(len(relative).to_bytes(8, "big"))
        digest.update(relative)
        digest.update(mode)
        content = path.read_bytes()
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


def _render_directory(source: Path, destination: Path, seed: ProjectSeed) -> None:
    """从本地示例或 AI 生成的工程目录复制文件并替换工程占位符。"""
    package = seed.config.get("java_package", "")
    replacements = {
        "__PROJECT_NAME__": seed.name,
        "__JAVA_PACKAGE__": package,
        "__JAVA_PACKAGE_PATH__": package.replace(".", "/"),
    }

    def substitute(value: str) -> str:
        for token, replacement in replacements.items():
            if token in value:
                if not replacement:
                    raise InitError(f"{seed.key} 工程源使用 {token}，请配置 java_package")
                value = value.replace(token, replacement)
        return value

    files = _local_source_files(source)
    if not files:
        raise InitError(f"{seed.key} 工程源目录没有文件：{source}")
    for file in files:
        relative = PurePosixPath(substitute(file.relative_to(source).as_posix()))
        if relative.is_absolute() or "\\" in str(relative) or any(
            part == ".." or part.casefold() == ".git" for part in relative.parts
        ):
            raise InitError(f"{seed.key} 工程源含不支持的文件路径：{file.relative_to(source)}")
        target = destination.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        content = file.read_bytes()
        try:
            content = substitute(content.decode("utf-8")).encode("utf-8")
        except UnicodeDecodeError:
            pass
        with target.open("xb") as stream:
            stream.write(content)
        target.chmod(0o755 if file.stat().st_mode & 0o111 else 0o644)


def _prepare(root: Path, seed: ProjectSeed, trd_id: str, workspace: Path,
             source_dir: Path | None = None) -> Path:
    source, rendered, build, work = (workspace / name for name in ("source", "rendered", "build", "work"))
    rendered.mkdir()
    if seed.revision == "source":
        if source_dir is None:
            raise InitError(f"{seed.key} 需要通过 --source-dir 提供示例或 AI 生成的工程目录")
        _render_directory(source_dir, rendered, seed)
    else:
        _git(root, "clone", "-q", "--no-checkout", "--", seed.config["template_url"], str(source),
             label=f"克隆 {seed.key} 模板")
        if _git(source, "cat-file", "-t", seed.revision, label="检查模板版本").strip() != b"commit":
            raise InitError(f"{seed.key} 的模板版本必须指向 Git 提交")
        _render(source, rendered, seed)
    shutil.copytree(rendered, build)
    for field, label in (("install_command", "安装依赖"), ("build_command", "构建验证")):
        args = seed.command_args(field)
        if not args:
            continue
        result = subprocess.run(args, cwd=build, capture_output=True, text=True, errors="replace")
        if result.returncode:
            details = (result.stdout + result.stderr).strip()[-2000:]
            raise InitError(f"{seed.key} {label}失败（退出码 {result.returncode}）：{details}")

    _git(root, "clone", "-q", "--no-checkout", "--", seed.config["url"], str(work), label=f"克隆 {seed.key} 空仓")
    if _git(work, "for-each-ref", "--format=%(refname)", label="检查克隆后的引用"):
        raise InitError(f"{seed.key} 远程仓库已有 Git 引用，请走已有项目迭代流程")
    shutil.copytree(rendered, work, dirs_exist_ok=True)
    _git(work, "symbolic-ref", "HEAD", f"refs/heads/{seed.branch}", label="设置默认分支")
    _git(work, "add", "--", ".", label="暂存生成文件")
    tracked = set(_git(work, "ls-files", "-z", label="检查生成文件").split(b"\0"))
    if any(str(path.relative_to(rendered)).encode() not in tracked for path in rendered.rglob("*") if path.is_file()):
        raise InitError(f"{seed.key} 模板跟踪了生成后被 .gitignore 忽略的文件，请修正模板")
    _git(work, "commit", "-qm", "chore: 初始化项目工程", "-m", _signature(seed, trd_id).decode(), label="创建首次提交")
    return work


def init_projects(root: Path, seeds: list[ProjectSeed], trd_id: str, check: bool,
                  source_dirs: dict[str, Path] | None = None) -> None:
    """预检所有新建仓库，再逐个构建和发布首次本地提交。"""
    source_dirs = source_dirs or {}
    resolved_seeds = []
    for seed in seeds:
        source_dir = source_dirs.get(seed.key)
        state = local_state(seed, trd_id)
        if seed.revision == "source":
            if source_dir is None and state != "done":
                raise InitError(f"{seed.key} 尚未提供工程源，请使用 --source-dir {seed.key}=<路径>")
            if source_dir is not None:
                if source_dir == seed.target or source_dir in seed.target.parents or seed.target in source_dir.parents:
                    raise InitError(f"{seed.key} 工程源与目标仓库目录重叠：{source_dir}")
                seed = replace(seed, source_digest=_source_digest(source_dir))
        elif source_dir is not None:
            raise InitError(f"{seed.key} 使用 Git 模板提交，不能同时传入 --source-dir")
        resolved_seeds.append(seed)
    seeds = resolved_seeds
    unknown_sources = set(source_dirs) - {seed.key for seed in seeds}
    if unknown_sources:
        raise InitError(f"--source-dir 指定了未登记的新仓库：{', '.join(sorted(unknown_sources))}")
    for seed in seeds:
        _git(root, "check-ref-format", "--branch", seed.branch, label=f"检查 {seed.key} 分支名")
        state = local_state(seed, trd_id)
        if state != "done":
            _remote_empty(root, seed)
        if check:
            detail = "已初始化" if state == "done" else "可初始化"
            source_label = ((f"工程源 SHA-256 {seed.source_digest}" if seed.source_digest else "原工程源")
                            if seed.revision == "source"
                            else f"模板提交 {seed.revision}")
            print(f"{seed.key}：{detail}，工程 {seed.name}，技术栈 {seed.config['stack']}，"
                  f"分支 {seed.branch}，{source_label}，目录 {seed.target}")
            if state != "done":
                if command := seed.config.get("install_command"):
                    print(f"  安装命令 {command}")
                print(f"  构建命令 {seed.config['build_command']}")
    if check:
        return

    for seed in seeds:
        try:
            if local_state(seed, trd_id) == "done":
                head = _git(seed.target, "rev-parse", "--short", "HEAD", label="查询本地提交").decode().strip()
                print(f"{seed.key}：已初始化，当前提交 {head}")
                continue
            target = seed.target
            target.parent.mkdir(parents=True, exist_ok=True)
            # 构建失败只清理临时工程。真正的目标仓库在构建和本地提交都成功后才更新。
            with tempfile.TemporaryDirectory(prefix=".vibe-init-", dir=target.parent) as temp:
                work = _prepare(root, seed, trd_id, Path(temp), source_dirs.get(seed.key))
                _remote_empty(root, seed)
                state = local_state(seed, trd_id)
                if state == "missing":
                    work.rename(target)
                elif state == "empty":
                    _git(target, "fetch", "-q", "--no-tags", "--", str(work), f"refs/heads/{seed.branch}",
                         label="导入已验证的首次提交")
                    _git(target, "switch", "-q", "-c", seed.branch, "FETCH_HEAD", label="检出初始化分支")
                head = _git(target, "rev-parse", "--short", "HEAD", label="查询本地提交").decode().strip()
                print(f"{seed.key}：已在 {seed.branch} 完成本地提交 {head}")
        except (OSError, InitError, tarfile.TarError) as e:
            raise InitError(f"{seed.key} 初始化失败：{e}") from e
