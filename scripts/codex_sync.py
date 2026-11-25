#!/usr/bin/env python3
"""把 Claude Code 执行层同步生成为 Codex 执行层（单一来源，薄适配）。

来源（人工维护）                     →  生成（勿手改）
.claude/skills/<name>/SKILL.md       →  .agents/skills/<name>/SKILL.md
.claude/agents/<name>.md             →  .codex/agents/<name>.toml

转换规则：
- Skill：保留名称与描述，复制随附的 Markdown、Python 脚本和 Codex 调用配置 agents/openai.yaml；
  argument-hint 变成正文「输入」说明；
  `$ARGUMENTS` 替换为参数占位；`/skill-name` 调用写法改为 Codex 的 `$skill-name`；
  正文开头加入 Codex 说明（如何派生子 Agent）。
- Agent：name / description / developer_instructions（正文 + 工具范围约束）；
  只读 Agent（无 Write/Edit 工具）追加"不得修改任何文件"的硬约束，
  因为 Codex 自定义 Agent 无法单独收窄工具或 sandbox。

用法：
  python3 scripts/codex_sync.py           # 生成 / 更新
  python3 scripts/codex_sync.py --check   # 只检查是否同步（CI 使用），不同步时退出码 1
仅使用标准库。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

GENERATED_MARK = "由 scripts/codex_sync.py 从 {src} 生成，请勿手改"


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ValueError("缺少 front matter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("front matter 未闭合")
    meta = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    return meta, text[end + 5:]


def skill_names(root: Path) -> list[str]:
    return sorted(p.parent.name for p in (root / ".claude/skills").glob("*/SKILL.md"))


def convert_commands(text: str, names: list[str]) -> str:
    """`/write-prd` → `$write-prd`；不影响 docs/prd 之类的路径。"""
    if not names:
        return text
    alt = "|".join(sorted(map(re.escape, names), key=len, reverse=True))
    return re.sub(rf"(?<![\w./-])/({alt})(?![\w-])", r"$\1", text)


def convert_skill(src: str, names: list[str], rel_src: str) -> str:
    meta, body = split_front_matter(src)
    name, desc = meta["name"], meta["description"]
    hint = meta.get("argument-hint", "")
    explicit = meta.get("disable-model-invocation", "").lower() == "true"
    arg = f"调用时附带的参数（格式：{hint}）" if hint else "调用时附带的参数"
    body = body.replace("输入：$ARGUMENTS", f"输入：{arg}")
    body = body.replace("$ARGUMENTS", "<参数>")
    body = re.sub(r"使用 Agent 工具调用\s*", "派生（spawn）", body)
    body = convert_commands(body, names)
    invocation = "显式调用。" if explicit else "显式调用，或描述任务由 Codex 自动匹配。"
    note = (
        f"<!-- {GENERATED_MARK.format(src=rel_src)} -->\n\n"
        f"> **Codex 用法**：`${name} <参数>` {invocation}\n"
        "> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，"
        "分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。\n"
    )
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n{note}\n{body.lstrip(chr(10))}"


def toml_literal_ml(text: str) -> str:
    if "'''" in text:
        raise ValueError("正文含 ''' ，无法写成 TOML 多行字面量")
    return "'''\n" + text.rstrip("\n") + "\n'''"


def toml_str(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def convert_agent(src: str, names: list[str], rel_src: str) -> str:
    meta, body = split_front_matter(src)
    tools = [t.strip() for t in meta.get("tools", "").split(",") if t.strip()]
    body = convert_commands(body, names).strip("\n")
    extra = [
        "",
        "## Codex 运行约束（由 codex_sync.py 追加）",
        "",
        f"- 你是由主会话（orchestrator）派生的子 Agent；不要再派生其他 Agent，完成后按「回传格式」回复。",
        f"- 工具范围与 Claude 版一致：{', '.join(tools) or '未限定'}。",
    ]
    if tools and not ({"Write", "Edit", "MultiEdit"} & set(tools)):
        extra.append("- **只读角色**：不得创建、修改、删除任何文件（包括通过 apply_patch 或 shell 重定向），只输出意见。")
    instructions = body + "\n" + "\n".join(extra) + "\n"
    return (
        f"# {GENERATED_MARK.format(src=rel_src)}\n"
        f"name = {toml_str(meta['name'])}\n"
        f"description = {toml_str(meta['description'])}\n"
        f"developer_instructions = {toml_literal_ml(instructions)}\n"
    )


def skill_resources(directory: Path) -> list[Path]:
    """识别 Skill 的 Markdown 资料、独立 Python 脚本与 Codex 界面配置。"""
    resources = [path for path in directory.rglob("*.md") if path != directory / "SKILL.md"]
    resources.extend(directory.rglob("scripts/*.py"))
    metadata = directory / "agents/openai.yaml"
    if metadata.is_file():
        resources.append(metadata)
    return resources


def build(root: Path) -> dict[Path, str]:
    """返回 {目标路径: 内容}。"""
    names = skill_names(root)
    out: dict[Path, str] = {}
    for f in sorted((root / ".claude/skills").glob("*/SKILL.md")):
        rel = f.relative_to(root).as_posix()
        target = root / ".agents/skills" / f.parent.name
        out[target / "SKILL.md"] = convert_skill(f.read_text(encoding="utf-8"), names, rel)
        for resource in sorted(skill_resources(f.parent)):
            marker = GENERATED_MARK.format(src=resource.relative_to(root).as_posix())
            header = f"<!-- {marker} -->" if resource.suffix == ".md" else f"# {marker}"
            out[target / resource.relative_to(f.parent)] = header + "\n" + resource.read_text(encoding="utf-8")
    for f in sorted((root / ".claude/agents").glob("*.md")):
        rel = f.relative_to(root).as_posix()
        out[root / ".codex/agents" / f"{f.stem}.toml"] = convert_agent(f.read_text(encoding="utf-8"), names, rel)
    return out


def stale_files(root: Path, expected: dict[Path, str]) -> list[Path]:
    """生成目录中存在、但来源已删除的文件。"""
    found = list((root / ".agents/skills").glob("*/SKILL.md")) + list((root / ".codex/agents").glob("*.toml"))
    for skill_dir in (root / ".agents/skills").glob("*/"):
        for resource in skill_resources(skill_dir):
            with resource.open(encoding="utf-8") as stream:
                if GENERATED_MARK.partition("{src}")[0] + ".claude/skills/" in stream.readline():
                    found.append(resource)
    return sorted(p for p in found if p not in expected)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="同步生成 Codex 执行层")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--check", action="store_true", help="只检查是否同步")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    expected = build(root)
    diff = [p for p, c in expected.items() if not p.is_file() or p.read_text(encoding="utf-8") != c]
    stale = stale_files(root, expected)
    if args.check:
        for p in diff:
            print(f"未同步：{p.relative_to(root)}")
        for p in stale:
            print(f"多余：{p.relative_to(root)}")
        if diff or stale:
            print("请运行：python3 scripts/codex_sync.py")
            return 1
        print(f"Codex 执行层已同步（{len(expected)} 个文件）")
        return 0
    for p in diff:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(expected[p], encoding="utf-8")
    for p in stale:
        p.unlink()
        for parent in p.parents:
            if root / ".agents/skills" not in parent.parents or any(parent.iterdir()):
                break
            parent.rmdir()
    print(f"已生成 / 更新 {len(diff)} 个文件，删除 {len(stale)} 个多余文件；共 {len(expected)} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())
