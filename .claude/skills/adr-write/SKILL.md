---
name: adr-write
description: 记录一个架构决策（ADR）：背景、决策、备选方案、后果。引入新技术、改变架构边界或出现技术争议时使用。
argument-hint: <决策主题>
---

# /adr-write：架构决策记录

输入：$ARGUMENTS

1. 搜索 `docs/adr/` 是否已有相关决策；若新决策将替代旧决策，记下旧 ADR-ID。
2. 调用 `architect` 子 Agent：
   - 【必读】`standards/21-ADR规范.md`、相关 TRD、旧 ADR
   - 【要求】至少两个备选方案；写明负面后果；refs 关联 TRD / 旧 ADR
3. `vibe.py lint`。
4. 提示技术负责人评审并 approve；若替代旧 ADR，提醒人类把旧 ADR 状态改为 Superseded（需 reopen 后修改或由人类直接编辑）。
