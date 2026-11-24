---
name: write-prd
description: 从需求起草或修改 PRD，先确认业务行为与验收标准。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/write-prd/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$write-prd <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $write-prd

输入：调用时附带的参数（格式：<需求描述或 PRD-ID>）

1. 读项目概览、PRD 规范和相关需求，先查已有 PRD。已批准的 PRD 由人类重新打开后再改。
2. 依照项目内的 [$grill-me](../grill-me/SKILL.md) 确认会影响范围、业务行为或验收的问题。从现有资料能确认的事项直接查证。
3. 调用 `product` 子 Agent，把确认结果写入精简 PRD。检查验收标准是否能从外部观察与验证。
4. 运行 `python3 scripts/vibe.py gate <PRD-ID>`，通过后把审批命令交给产品负责人。获批后可用 `$write-trd <PRD-ID>`。
