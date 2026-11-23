---
name: task-breakdown
description: 把已批准的 TRD（或设计卡）拆解为可独立交付的 TASK 卡，标注仓库、覆盖的设计项、依赖与验收标准，并识别可并行的任务。任务拆解阶段（P4）使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/task-breakdown/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$task-breakdown <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $task-breakdown：任务拆解（P4）

输入：调用时附带的参数（格式：<TRD-ID>）

1. `python3 scripts/vibe.py gate <TRD-ID>` 且 TRD 为 Approved；有 UI 的需求确认 UXD 已 Approved。
2. 读 `standards/30-任务拆解规范.md`、TRD 全文、`config/repositories.yaml`。
3. 拆解（由你——orchestrator——完成，必要时调用 `architect` 只读确认依赖）：
   - 一个任务 = 一个仓库 + 一个 PR，≤ 1 人日；
   - 契约 / 迁移类任务排在前面；
   - 每个 TD 至少被一个任务覆盖。
4. 为每个任务执行：
   ```bash
   python3 scripts/vibe.py new TASK --title "<简述>" --refs <TRD-ID>
   ```
   填写 `repo`（仓库名）、`covers`、`assignee`（取该仓库的 `owner_agent`：frontend-dev / backend-dev / qa）、目标、输入文档、范围、验收标准、依赖。
5. 输出任务依赖图与并行建议：

   ```
   TASK-002 后端：data_source 字段与迁移      ─┐
   TASK-003 后端：栏目接口返回 data_source    ─┼─▶ TASK-005 QA：验收
   TASK-004 前端：渲染分发（依赖 API-001）    ─┘
   可并行：TASK-002/003 与 TASK-004（契约已 Approved）
   ```
6. 对每个任务运行 `vibe.py gate TASK-xxx`（DoR）；`vibe.py trace` 检查无 TD 遗漏。
7. 请技术负责人确认任务拆解（G4），确认后进入 `$implement`。
