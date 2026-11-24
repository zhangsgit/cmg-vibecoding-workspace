---
name: grill-me
description: 通过逐轮提问确定需求、方案或决策。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/grill-me/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$grill-me <参数>` 显式调用。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

先查项目资料和现有实现，解决可自行验证的事实。把剩余问题按决策依赖排列。

每轮只问前提已明确、答案会改变交付的问题，给出可选项、推荐答案和理由。等用户回复后继续追问受该答案影响的事项。写 PRD 时优先确认范围、业务规则、异常和验收结果。

最后复述确认结果。得到用户确认后，把结论交给调用本技能的流程。
