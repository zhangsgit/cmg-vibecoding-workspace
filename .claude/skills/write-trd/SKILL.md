---
name: write-trd
description: 基于已批准的 PRD 和实际代码起草 TRD，明确各仓库的实施与验证。
argument-hint: <PRD-ID 或 TRD-ID>
---

# /write-trd

输入：$ARGUMENTS

1. 运行 `python3 scripts/vibe.py gate <PRD-ID> --ready`。修改已批准的 TRD 时，由人类先重新打开文档。
2. 读 TRD 规范与目标仓库规则，缺少本地代码时用 `/repo-sync` 准备。调用 `architect` 子 Agent 调研代码并写 TRD，包含目标仓库、设计项、实施顺序和验证要点。
3. 涉及鉴权、个人信息、资金、上传、第三方集成或新依赖时，调用 `security` 子 Agent 检查设计。把确认结果落实到 TRD。
4. 运行 `python3 scripts/vibe.py gate <TRD-ID>`，通过后把审批命令交给技术负责人。获批后可用 `/to-tickets <TRD-ID>`。
