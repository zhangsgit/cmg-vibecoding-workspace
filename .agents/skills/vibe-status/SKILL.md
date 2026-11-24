---
name: vibe-status
description: 汇总 PRD、TRD 审批进度、任务依赖及下一步。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/vibe-status/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$vibe-status <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $vibe-status

运行 `python3 scripts/vibe.py status`、`python3 scripts/vibe.py lint` 和 `python3 scripts/vibe.py trace`。简报按 PRD、TRD、任务整理。对正在实施的 TRD，运行 `vibe.py tickets <TRD-ID>` 查看可开工项和依赖。写清待审批文档、阻塞和实际交付。
