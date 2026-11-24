---
name: write-prd
description: 从需求起草或修改 PRD，先确认业务行为与验收标准。
argument-hint: <需求描述或 PRD-ID>
---

# /write-prd

输入：$ARGUMENTS

1. 读项目概览、PRD 规范和相关需求，先查已有 PRD。已批准的 PRD 由人类重新打开后再改。
2. 依照项目内的 [/grill-me](../grill-me/SKILL.md) 确认会影响范围、业务行为或验收的问题。从现有资料能确认的事项直接查证。
3. 调用 `product` 子 Agent，把确认结果写入精简 PRD。检查验收标准是否能从外部观察与验证。
4. 运行 `python3 scripts/vibe.py gate <PRD-ID>`，通过后把审批命令交给产品负责人。获批后可用 `/write-trd <PRD-ID>`。
