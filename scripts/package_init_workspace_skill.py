#!/usr/bin/env python3
"""从同一份 Skill 源生成可独立安装的 ZIP，不修改用户级目录。"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

import codex_sync


def package(root: Path, output: Path, source: str | None = None, version: str | None = None) -> None:
    """打包 Codex 入口及启动资源，默认版本与框架清单一致。"""
    from importlib.util import module_from_spec, spec_from_file_location
    skill = root / ".claude/skills/init-workspace"
    bootstrap = skill / "scripts/bootstrap.py"
    spec = spec_from_file_location("workspace_bootstrap", bootstrap)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        source = module.validate_source(source or module.DEFAULT_SOURCE)
    except module.BootstrapError as exc:
        raise ValueError(str(exc)) from None
    version = version or re.search(r"^version: (\S+)$", (root / "framework.yaml").read_text(), re.M)[1]
    if not re.fullmatch(r"v?\d+\.\d+\.\d+", version):
        raise ValueError("打包版本必须是确定的发布版本")
    version = version.removeprefix("v")
    body = codex_sync.convert_skill((skill / "SKILL.md").read_text(encoding="utf-8"),
                                    codex_sync.skill_names(root), ".claude/skills/init-workspace/SKILL.md")
    # 独立包不引用框架内的 Agent 分派规范，也不带项目内生成文件标记。
    body = "\n".join(line for line in body.splitlines() if not line.startswith(
        ("<!-- 由 scripts/codex_sync.py", "> 文中「调用"))) + "\n"
    script = bootstrap.read_text(encoding="utf-8")
    import json
    script = re.sub(r"^DEFAULT_SOURCE = .*$", lambda _: "DEFAULT_SOURCE = " + json.dumps(source), script, flags=re.M)
    script = re.sub(r"^DEFAULT_VERSION = .*$", lambda _: "DEFAULT_VERSION = " + json.dumps(version), script, flags=re.M)
    output.parent.mkdir(parents=True, exist_ok=True)
    # 独占创建，防止意外覆盖已有安装包或源文件。
    with ZipFile(output, "x", ZIP_DEFLATED) as archive:
        archive.writestr("init-workspace/SKILL.md", body)
        archive.writestr("init-workspace/scripts/bootstrap.py", script)


def main() -> int:
    """只生成安装包；解压到用户目录由用户明确发起。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source")
    parser.add_argument("--version")
    args = parser.parse_args()
    try:
        package(Path(__file__).resolve().parents[1], args.output, args.source, args.version)
        print(f"已生成用户级 Skill 安装包：{args.output.resolve()}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
