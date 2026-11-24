#!/usr/bin/env python3
"""按固定框架版本创建业务主工作区，项目资料通过标准输入的 JSON 对象传入。"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import vibe
import vibe_framework


class WorkspaceError(Exception):
    """可以报告给用户并修正后重试的初始化错误。"""


def git(root: Path, *args: str, check: bool = True) -> str:
    """在指定目录运行 Git，并保留可用于排查的错误原因。"""
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if result.returncode and check:
        raise WorkspaceError(f"Git {args[0]} 失败（{root}）：{result.stderr.strip()}")
    return result.stdout.strip() if result.returncode == 0 else ""


def field(data: dict, key: str, label: str, *, multiline: bool = False) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise WorkspaceError(f"请提供{label}（{key}）")
    if any(ord(char) < 32 and not (multiline and char in "\r\n\t") for char in value):
        raise WorkspaceError(f"{label}包含不支持的控制字符")
    return value.strip().replace("\r\n", "\n").replace("\r", "\n")


def git_address(value: str, label: str) -> str:
    """接受普通 Git 地址和本地路径，拦截外部命令传输和 URL 内的凭证。"""
    if value.startswith("-") or "::" in value or any(ord(char) < 32 for char in value):
        raise WorkspaceError(f"{label}格式无效")
    if "://" in value:
        parsed = urlsplit(value)
        if parsed.scheme not in ("https", "http", "ssh", "git", "file"):
            raise WorkspaceError(f"{label}使用了不支持的 Git 协议")
        if parsed.password is not None or (parsed.scheme != "ssh" and parsed.username is not None):
            raise WorkspaceError(f"{label}请使用不带凭证的地址，通过 Git 或 SSH 提供认证")
        if parsed.query or parsed.fragment or (parsed.scheme != "file" and not parsed.hostname):
            raise WorkspaceError(f"{label}格式无效，请使用标准 Git 克隆地址")
    elif not re.fullmatch(r"(?:[^@/:\s]+@)?[^/:\s]+:[^:\s]+", value):
        path = Path(value).expanduser()
        if not path.is_absolute() and not path.exists():
            raise WorkspaceError(f"{label}需要 Git 克隆地址或本地仓库路径")
        value = str(path.resolve())
    return value


def read_details(data: object, cwd: Path) -> tuple[dict, dict]:
    """校验项目字段并转换为现有项目配置能读取的结构。"""
    if not isinstance(data, dict):
        raise WorkspaceError("项目资料需要是 JSON 对象")
    details = {
        "project": field(data, "project", "项目英文标识"),
        "name": field(data, "name", "项目名称"),
        "description": field(data, "description", "项目描述", multiline=True),
        "approver_G1": field(data, "product_owner", "产品负责人"),
        "approver_G3": field(data, "technical_owner", "技术负责人"),
        "origin": git_address(field(data, "origin", "主工作区远端地址"), "主工作区远端地址") if "origin" in data else "",
    }
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", details["project"]):
        raise WorkspaceError("项目英文标识需以小写英文字母开头，可包含数字和连字符")
    for key in ("name", "approver_G1", "approver_G3"):
        # 现有项目配置读取器只支持单行标量，井号会截断值。
        if re.search(r'[#"\\]', details[key]) or details[key].startswith("'") or details[key].endswith("'"):
            raise WorkspaceError(f"{key} 请使用不带井号、双引号、反斜杠或首尾引号的单行值")

    entries = data.get("repositories", [])
    if not isinstance(entries, list):
        raise WorkspaceError("业务仓库（repositories）需要是列表")
    repositories = {}
    for index, repo in enumerate(entries, start=1):
        label = f"业务仓库第 {index} 项"
        if not isinstance(repo, dict):
            raise WorkspaceError(f"{label}需要是 JSON 对象")
        url = git_address(field(repo, "url", f"{label}的地址"), f"{label}地址")
        name = vibe.repo_name(url)
        if not re.fullmatch(r"[\w-]+", name) or name in repositories or name == "hub":
            raise WorkspaceError(f"{label}的仓库名无效、重复或为保留值 hub：{name}")
        if url == details["origin"]:
            raise WorkspaceError(f"{label}需使用独立于主工作区的地址")
        branch = field(repo, "default_branch", f"{label}的默认分支")
        if branch.startswith("-") or git(cwd, "check-ref-format", "--branch", branch, check=False) != branch:
            # 拒绝 Git 将分支简写解析成另一个分支的情况。
            raise WorkspaceError(f"{label}的默认分支无效：{branch}")
        role = field(repo, "role", f"{label}的开发职责")
        if role not in ("frontend", "backend"):
            raise WorkspaceError(f"{label}的开发职责需为 frontend 或 backend")
        if any(char in url + branch for char in ('"', '\\')):
            raise WorkspaceError(f"{label}的地址和默认分支不能包含双引号或反斜杠")
        repositories[name] = {"url": url, "default_branch": branch, "owner_agent": f"{role}-dev"}
    return details, repositories


def fill_project(root: Path, details: dict, repositories: dict) -> None:
    """填充框架生成的项目资料，保留概览和 README 的其他章节。"""
    def scalar(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    project_file = root / "config/project.yaml"
    project_lines = project_file.read_text(encoding="utf-8").splitlines()
    project_values = {key: details[key] for key in ("project", "name", "approver_G1", "approver_G3")}
    project_values["topology"] = "nested"
    for key, value in project_values.items():
        indexes = [index for index, line in enumerate(project_lines) if line.startswith(f"{key}:")]
        if len(indexes) != 1:
            raise WorkspaceError(f"项目配置模板需要且只能有一个 {key} 字段")
        project_lines[indexes[0]] = f"{key}: {scalar(value)}"
    project_file.write_text("\n".join(project_lines) + "\n", encoding="utf-8")

    repo_file = root / "config/repositories.yaml"
    # 保留登记说明，替换整个示例仓库列表。
    sections = re.split(r"^repositories:", repo_file.read_text(encoding="utf-8"), maxsplit=1, flags=re.M)
    if len(sections) != 2:
        raise WorkspaceError("业务仓库配置模板缺少 repositories 字段")
    instructions = sections[0]
    lines = [instructions.rstrip(), "", "repositories:" if repositories else "repositories: {}"]
    for name, entry in repositories.items():
        lines.append(f"  {name}:")
        lines.extend(f"    {key}: {scalar(value)}" for key, value in entry.items())
    repo_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    readme = root / "README.md"
    description = details["description"]
    replace_intro(readme, "## 项目简介", description, name=details["name"])
    overview = root / "docs/project/overview.md"
    owners = ("| 角色 | 人员 | 审批的门禁 |\n| --- | --- | --- |\n"
              f"| 产品负责人 | {details['approver_G1'].replace('|', '&#124;')} | PRD |\n"
              f"| 技术负责人 | {details['approver_G3'].replace('|', '&#124;')} | TRD |")
    replace_intro(overview, "## 5. 团队与审批", owners)
    replace_intro(overview, "## 1. 项目是什么", description)


def replace_intro(path: Path, heading: str, content: str, *, name: str | None = None) -> None:
    """替换指定模板章节，模板不匹配时提示而非生成缺少项目信息的文档。"""
    text = path.read_text(encoding="utf-8")
    pattern = rf"^({re.escape(heading)})\n.*?(?=^## |\Z)"
    text, count = re.subn(pattern, lambda match: f"{match[1]}\n\n{content}\n\n", text, flags=re.M | re.S)
    if count != 1:
        raise WorkspaceError(f"{path.name} 的模板章节不匹配：{heading}")
    if name is not None:
        text = text.replace("<项目名>", name)
    path.write_text(text, encoding="utf-8")


def existing_workspace(target: Path, details: dict) -> dict | None:
    """区分空目录、可复用项目及必须由用户决定如何处理的目录。"""
    if target.is_symlink():
        raise WorkspaceError(f"目标路径是符号链接，请直接指定实际工作区路径：{target}")
    if not target.exists() or (target.is_dir() and not any(target.iterdir())):
        return None
    if target.is_dir() and (target / vibe_framework.LOCK).is_file():
        config = target / "config/project.yaml"
        if config.is_file() and vibe.project_value(target, "project"):
            project = vibe.project_value(target, "project")
            if project != details["project"]:
                raise WorkspaceError(f"目录已属于项目 {project}，请为 {details['project']} 选择其他目录：{target}")
            if (target / ".git").exists() and git(target, "show", f"HEAD:{vibe_framework.LOCK}", check=False):
                if details["origin"] and git(target, "config", "--local", "--get", "remote.origin.url", check=False) != details["origin"]:
                    raise WorkspaceError(f"现有工作区的 origin 与本次提供的地址不同：{target}")
                return result(target, "exists")
        raise WorkspaceError(f"目录中的工作区初始化未完成，请先确认如何继续：{target}")
    raise WorkspaceError(f"目标路径已有内容，请选择空目录或其他路径：{target}")


def result(root: Path, status: str) -> dict:
    return {"status": status, "path": str(root), "version": vibe_framework.read_lock(root)["version"],
            "commit": git(root, "rev-parse", "HEAD")}


def initialize(target: Path, source: str, version: str, details: dict, repositories: dict) -> dict:
    """先在同级临时目录建好并提交，验证成功后才放到目标路径。"""
    if existing := existing_workspace(target, details):
        return existing
    if not target.parent.is_dir():
        raise WorkspaceError(f"目标目录的上级不存在：{target.parent}")
    with TemporaryDirectory(prefix=".vibe-init-", dir=target.parent) as temp:
        stage = Path(temp) / target.name
        stage.mkdir()
        git(stage, "init", "--quiet", "--template=", "--initial-branch=main")
        vibe_framework.init(stage, source, version)
        fill_project(stage, details, repositories)
        if issues := vibe.lint(stage):
            raise WorkspaceError("工作区 lint 未通过：\n" + "\n".join(issues))
        if details["origin"]:
            git(stage, "remote", "add", "origin", details["origin"])
        git(stage, "add", "--all")
        git(stage, "commit", "--quiet", "-m", "chore: 初始化项目工作区")
        created = result(stage, "created")
        # 同一文件系统内改名。期间目标变为非空目录时，系统拒绝覆盖。
        if existing := existing_workspace(target, details):
            return existing
        stage.rename(target)
        return {**created, "path": str(target)}


def main(argv: list[str] | None = None) -> int:
    """解析命令参数，并以 JSON 返回工作区路径、版本和本地提交号。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="目标工作区路径（上级目录需已存在）")
    parser.add_argument("--source", required=True, help="允许使用的框架源仓库")
    parser.add_argument("--version", required=True, help="固定的框架发布标签，例如 v1.1.0")
    args = parser.parse_args(argv)
    try:
        details, repositories = read_details(json.load(sys.stdin), Path.cwd())
        source = git_address(args.source, "框架源地址")
        if Path(source).is_absolute():
            # 通过 Git 的文件传输读取本地源，避免克隆时尝试为源对象建立硬链接。
            source = Path(source).as_uri()
        version = ".".join(map(str, vibe_framework.semver(args.version)))
        path = args.target.expanduser()
        target = path.parent.resolve() / path.name
        print(json.dumps(initialize(target, source, version, details, repositories), ensure_ascii=False))
    except (WorkspaceError, vibe_framework.FrameworkError, OSError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
