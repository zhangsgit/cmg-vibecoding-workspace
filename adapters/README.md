# 适配层说明

规范层（`AGENTS.md`、`standards/`、`templates/`、`scripts/`）与 AI 工具无关；执行层按工具适配。当前仅实现 Claude Code。

## Claude Code → 其他工具映射（供后续生成 Codex 版参考）

| Claude Code | 作用 | Codex 对应（以当时版本为准） |
|---|---|---|
| `CLAUDE.md`（`@AGENTS.md` 引用） | 项目入口规则 | `AGENTS.md`（Codex 原生读取） |
| `.claude/agents/*.md` | 专业子 Agent | `.codex/agents/*` 或自定义 profile |
| `.claude/skills/*/SKILL.md` | 工作技能 / 斜杠命令 | Codex skills / prompts |
| `.claude/hooks/guard.py` + `settings.json` | 门禁拦截 | Codex 执行策略 / sandbox + CI 校验 |
| SessionStart 注入 `vibe.py status` | 会话上下文 | 在 AGENTS.md 中要求先执行 status |

## 生成其他版本的原则

1. 不复制规范内容，只做"薄适配"——引用 `standards/` 与 `templates/`。
2. 工具没有 hooks 能力时，必须用 CI（`.github/workflows/docs-lint.yml`）与分支保护兜底审批规则。
3. 子 Agent 的职责、必读、禁止、回传格式与 `.claude/agents/` 保持一致。
