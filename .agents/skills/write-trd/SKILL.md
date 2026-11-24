---
name: write-trd
description: 基于已批准的 PRD 和实际代码起草 TRD，明确各仓库的实施与验证。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/write-trd/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$write-trd <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $write-trd

输入：调用时附带的参数（格式：<PRD-ID 或 TRD-ID>）

1. 运行 `python3 scripts/vibe.py gate <PRD-ID> --ready`。修改已批准的 TRD 时，由人类先重新打开文档。
2. 读 TRD 规范与目标仓库规则，缺少本地代码时用 `$repo-sync` 准备。调用 `architect` 子 Agent 调研代码并写 TRD，包含目标仓库、设计项、实施顺序和验证要点。
3. 涉及鉴权、个人信息、资金、上传、第三方集成或新依赖时，调用 `security` 子 Agent 检查设计。把确认结果落实到 TRD。
4. 运行 `python3 scripts/vibe.py gate <TRD-ID>`，通过后把审批命令交给技术负责人。获批后可用 `$to-tickets <TRD-ID>`。
