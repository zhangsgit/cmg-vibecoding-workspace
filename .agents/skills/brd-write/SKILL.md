---
name: brd-write
description: 起草或修改 BRD（立项文档，含新闻稿与 FAQ）。新产品或重大新方向立项时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/brd-write/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$brd-write <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $brd-write：立项（P0）

输入：调用时附带的参数（格式：<产品构想或 BRD-ID>）

1. 若输入是已有 BRD-ID 且为 Approved：提示需人类先 reopen，停止。
2. 派生（spawn）`product` 子 Agent，分派消息包含：
   - 【任务】起草 / 修改 BRD
   - 【必读】`standards/10-BRD规范.md`、`docs/project/overview.md`、人类提供的材料路径
   - 【输入】人类的原始描述（原文转述，不加工）
   - 【回传】按 `standards/01-Agent协作规范.md` 第 5 节格式
3. 收到回传后：运行 `python3 scripts/vibe.py lint` 与 `gate <BRD-ID>`。
4. 把 Open TBD 一次性整理给人类（按影响排序，每个附推荐答案）；人类回答后再调 `product` 写回结论。
5. 门禁通过后告诉人类：
   ```
   请评审 docs/brd/BRD-xxx.md，通过后执行：
   python3 scripts/vibe.py approve BRD-xxx --by <姓名>
   ```
