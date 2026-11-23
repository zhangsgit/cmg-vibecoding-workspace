# 适配层说明

规范层（`AGENTS.md`、`standards/`、`templates/`、`scripts/vibe.py`）与 AI 工具无关；执行层按工具适配。当前支持 **Claude Code** 与 **Codex**。

## 1. 单一来源

```
.claude/agents/*.md      ──┐                       ┌──▶ .codex/agents/*.toml
.claude/skills/*/SKILL.md ─┴─ scripts/codex_sync.py ┴──▶ .agents/skills/*/SKILL.md
.claude/hooks/guard.py   ◀── 两个工具共用（.claude/settings.json 与 .codex/hooks.json 都调用它）
```

- 只修改 `.claude/` 下的 Agent 与 Skill，然后运行 `python3 scripts/codex_sync.py`；
- 生成文件头部带「请勿手改」标记；CI 运行 `codex_sync.py --check`，不同步则失败。
- 执行层随框架一起版本化：项目中通过 `python3 scripts/vibe.py framework status / upgrade` 查看与升级（见 `standards/README.md`「升级框架」）。

## 2. 映射表

| 能力 | Claude Code | Codex | 差异与处理 |
|---|---|---|---|
| 项目规则入口 | `CLAUDE.md`（`@AGENTS.md`） | `AGENTS.md`（原生读取，第 8 节为 Codex 补充） | — |
| 代码仓库入口 | `CLAUDE.md` = `@AGENTS.md` | `AGENTS.md` | 模板见 `templates/repo/` |
| 子 Agent | `.claude/agents/*.md` | `.codex/agents/*.toml`（name / description / developer_instructions） | Codex 自定义 Agent 不能单独收窄工具或 sandbox，只读角色改为在指令中硬约束，并由 hook 兜底 |
| Skill | `.claude/skills/`，`/name` 调用 | `.agents/skills/`，`$name` 或 `/skills` 调用 | `argument-hint` / `$ARGUMENTS` 转为正文说明 |
| 编排 | 主会话 = orchestrator，子 Agent 不能再派生 | 主会话 = orchestrator；Skill / AGENTS.md 要求委派时 Codex 会派生子 Agent | 统一约定只由主会话派生 |
| 审批拦截 | `PreToolUse`（Edit/Write/Bash）→ `guard.py` | `PreToolUse`（apply_patch/Bash）→ `guard.py` | `guard.py` 同时解析 apply_patch 补丁 |
| 命令禁止 | `settings.json` 的 `permissions.deny` | `.codex/rules/vibe.rules`（`prefix_rule`，`forbidden`） | — |
| 会话上下文 | `SessionStart` → `vibe.py status --brief` | `SessionStart` → 同一命令 | Codex 版用 `git rev-parse --show-toplevel` 定位根目录 |
| 最后防线 | CI + CODEOWNERS + 分支保护 | 同左 | — |

## 3. Codex 使用前提

1. **信任项目**：项目 `.codex/` 下的 hooks 与 rules 只在项目被信任时加载。首次在控制面仓库启动 Codex 时选择信任。
2. **审核 hooks**：Codex 要求先审核非托管 hooks 才会运行；在 CLI 中执行 `/hooks` 审核通过。`hooks.json` 内容一改，就需要重新审核。
3. **控制面必须是 git 仓库，且在控制面根目录启动**：hooks 依靠 `git rev-parse --show-toplevel` 定位根目录。不要在 `repos/<仓库名>/` 里启动 Codex，否则定位到的是业务仓库，门禁与规范都不会生效。nested 拓扑下业务代码在工作目录之内，`workspace-write` 沙箱无需额外配置可写目录。
4. **验证规则**（可选）：

   ```bash
   codex execpolicy check --rules .codex/rules/vibe.rules -- python3 scripts/vibe.py reopen PRD-001 --reason x
   ```

> Codex 功能演进快（hooks、rules 都标记为实验性）。本适配基于 2026-11 的官方文档；升级 Codex 后如果行为变化，以官方文档为准，并更新本文件与 `.codex/`。

## 4. 适配其他工具的原则

1. 不复制规范内容，只做「薄适配」：引用 `standards/` 与 `templates/`，Agent / Skill 从 `.claude/` 生成。
2. 工具没有 hook 能力时，必须用 CI（`.github/workflows/docs-lint.yml`）与分支保护兜底审批规则。
3. 子 Agent 的职责、必读、禁止、回传格式与 `.claude/agents/` 保持一致。
