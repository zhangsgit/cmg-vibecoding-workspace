---
name: ux-write
description: 起草或修改 UXD（信息架构、流程、页面状态、交互、文案）。需求有用户界面且 PRD 已批准时使用（P2）。
argument-hint: <PRD-ID | UXD-ID>
---

# /ux-write：体验设计（P2）

输入：$ARGUMENTS

1. `python3 scripts/vibe.py gate <PRD-ID>` → PRD 必须已 Approved。
2. 需求无 UI：在跟踪任务卡中注明「P2 N/A：原因」，结束。
3. 调用 `ux-designer` 子 Agent：
   - 【必读】`standards/12-UX设计规范.md`、PRD、前端仓库现有页面（只读）
   - 【输入】人类提供的视觉稿链接或设计约束
4. 回传后 `vibe.py lint` / `gate <UXD-ID>`；TBD 汇总给人类。
5. 门禁通过：提示设计负责人评审并执行 `python3 scripts/vibe.py approve UXD-xxx --by <姓名>`。

UXD 可与 TRD 并行（都依赖 PRD），但前端任务需等 UXD Approved。
