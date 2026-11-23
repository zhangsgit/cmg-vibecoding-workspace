---
name: prd-write
description: 起草或修改 PRD（完整或轻量需求卡），包括 FR/BR/AC/异常边界/TBD。需求阶段（P1）使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/prd-write/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$prd-write <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $prd-write：需求（P1）

输入：调用时附带的参数（格式：<需求描述 | PRD-ID> [--lite]）

1. 确认轨道：读跟踪任务卡的 `track`；lite 轨道使用需求卡（`--lite`）。
2. 若有上游 BRD：`python3 scripts/vibe.py gate <BRD-ID>` 应已 Approved，否则先完成 P0。
3. 若目标 PRD 已 Approved：提示人类先 reopen，停止。
4. 调用 `product` 子 Agent：
   - 【必读】`standards/11-PRD规范.md`、`standards/02-文档通用规范.md`、`docs/project/overview.md`、上游 BRD
   - 【输入】人类原始诉求、已确认的答复
   - 【边界】只写 Why / What
5. 回传后：`vibe.py lint`、`vibe.py gate <PRD-ID>`（lint 会检查必填章节、AC 优先级、正文未决标记、需求章节模糊词）。
6. **建议**同时调用 `qa`（只读）检查 AC 可测性、调用 `architect`（只读）检查技术可行性风险——各自只回传问题清单，由 product 统一修改。
7. 汇总 Open TBD 给人类；回答后由 product 写回。
8. 门禁通过：提示人类评审并执行 `python3 scripts/vibe.py approve PRD-xxx --by <姓名>`。
