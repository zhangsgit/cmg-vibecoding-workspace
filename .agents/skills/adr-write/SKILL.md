---
name: adr-write
description: 记录一个架构决策（ADR）：背景、决策、备选方案、后果。引入新技术、改变架构边界或出现技术争议时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/adr-write/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$adr-write <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $adr-write：架构决策记录

输入：调用时附带的参数（格式：<决策主题>）

1. 搜索 `docs/adr/` 是否已有相关决策；若新决策将替代旧决策，记下旧 ADR-ID。
2. 调用 `architect` 子 Agent：
   - 【必读】`standards/21-ADR规范.md`、相关 TRD、旧 ADR
   - 【要求】至少两个备选方案；写明负面后果；refs 关联 TRD / 旧 ADR
3. `vibe.py lint`。
4. 提示技术负责人评审并 approve；若替代旧 ADR，提醒人类把旧 ADR 状态改为 Superseded（需 reopen 后修改或由人类直接编辑）。
