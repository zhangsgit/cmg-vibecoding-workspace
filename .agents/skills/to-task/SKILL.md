---
name: to-task
description: 把已批准的 TRD 拆成可独立验证的任务，写进一份带依赖和执行状态的任务文档。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/to-task/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$to-task <参数>` 显式调用。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $to-task

输入：调用时附带的参数（格式：<TRD-ID>）

1. 运行 `python3 scripts/vibe.py gate <TRD-ID> --ready`。读取 TRD、PRD、[任务拆解规范](../../../standards/30-任务拆解规范.md)和对应的现有任务文档。门禁失败时先解决上游问题。复用 TRD 的现状与目标及实施依赖（兼容旧版现状分析）；拆分边界或依赖依据不足、代码已变化时，按需核对 TRD 引用的代码入口和相关仓库规则，不重复完整技术调研。发现与已批准方案冲突时，停止受影响的拆分并按上游流程处理。
2. 按可独立验收的行为切分。能一起实现和验收的改动合为一项。一个任务包含实现与测试，可以跨仓库。为每项确定 TD、仓库、验收标准和必须先完成的依赖。大范围机械迁移按「先兼容、再迁移、最后清理」编排。
3. 按推荐执行顺序，串行运行 `python3 scripts/vibe.py new TASK --title "<标题>" --refs <TRD-ID>`，分配 TASK 编号并把任务追加到同一份 `tasks/<TRD-ID>-tasks.md`。填写 `repos`、`covers`、`blocked_by`、交付行为和验收标准。已有任务保持原编号和进度，重试时补齐缺少的条目。
4. 运行 `python3 scripts/vibe.py tickets <TRD-ID>`，修正结构校验问题；按任务拆解规范对照 TRD 核对整组任务的语义覆盖及验收标准，补齐遗漏后交付任务文档和可开工列表。用户可先调整清单，再用 `$implement <TRD-ID>` 确认采用并连续执行，或用 `$implement <TASK-ID>` 单独执行一项。
