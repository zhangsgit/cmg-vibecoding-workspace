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
2. 按可独立验收的行为切分。能一起实现和验收的改动合为一项。一个任务包含实现与测试，可以跨仓库。为每项确定 TD、仓库、带唯一编号的验收标准及必须先完成的依赖。以快速单元测试推进 TDD，集成测试用于验收；关联已有测试避免重复，人工验收固定步骤。大范围机械迁移按「先兼容、再迁移、最后清理」编排。
3. 按推荐执行顺序，串行运行 `python3 scripts/vibe.py new TASK --title "<标题>" --refs <TRD-ID>`，分配 TASK 编号并把任务追加到同一份 `tasks/<TRD-ID>-tasks.md`。按当前 TASK 模板填写 `task_schema: 2`、任务类型、`repos`、`covers`、`blocked_by`、交付行为和验收标准。在唯一的 `json acceptance` 块中填写逐项计划：方法、入口、命令、环境、数据准备和清理，安排基线引用；拆分时无需生成全部可执行测试，基线和运行结果留待实施填写。纯验证任务声明 `task_kind: verification`，记录被测范围而不制造业务提交。已有任务保留编号和历史，未完成任务恢复实施前补齐新格式，旧 Done 不追补测试先行历史。
4. 运行 `python3 scripts/vibe.py tickets <TRD-ID>`，修正结构校验问题；按任务拆解规范对照 TRD 核对整组任务的语义覆盖及验收标准，对每个新格式任务运行 `python3 scripts/vibe.py task-check <TASK-ID> --phase plan`。核对预期来自确认的业务要求而不是当前实现，数据使用隔离环境且可重复清理；无法自动准备的前置条件写明人工步骤与责任。补齐遗漏后交付任务文档和可开工列表，说明实现状态与验收状态独立、受阻记录恢复条件。用户可先调整清单，再用 `$implement <TRD-ID>` 确认采用并连续执行，或用 `$implement <TASK-ID>` 单独执行一项。
