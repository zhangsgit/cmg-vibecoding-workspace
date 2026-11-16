---
name: ux-write
description: 起草或修改 UXD（信息架构、流程、页面状态、交互、文案）。需求有用户界面且 PRD 已批准时使用（P2）。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/ux-write/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$ux-write <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $ux-write：体验设计（P2）

输入：调用时附带的参数（格式：<PRD-ID | UXD-ID>）

1. `python3 scripts/vibe.py gate <PRD-ID>` → PRD 必须已 Approved。
2. 需求无 UI：在跟踪任务卡中注明「P2 N/A：原因」，结束。
3. 调用 `ux-designer` 子 Agent：
   - 【必读】`standards/12-UX设计规范.md`、PRD、前端仓库现有页面（只读）
   - 【输入】人类提供的视觉稿链接或设计约束
4. 回传后 `vibe.py lint` / `gate <UXD-ID>`；TBD 汇总给人类。
5. 门禁通过：提示设计负责人评审并执行 `python3 scripts/vibe.py approve UXD-xxx --by <姓名>`。

UXD 可与 TRD 并行（都依赖 PRD），但前端任务需等 UXD Approved。
