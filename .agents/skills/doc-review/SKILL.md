---
name: doc-review
description: 按对应规范的检查清单评审PRD 或 TRD，输出分级问题清单。提交人工审批前、或人类要求 AI 预审时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/doc-review/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$doc-review <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $doc-review：文档预审

输入：调用时附带的参数（格式：<文档 ID>）

1. 定位文档，读取其 `type`，加载对应规范（见 `standards/README.md`）及其「检查清单」。
2. 运行 `python3 scripts/vibe.py lint` 与 `python3 scripts/vibe.py gate <ID>`，纳入机器检查结果。与当前文档和依赖无关的 lint 问题单独报告。
3. 逐项人工检查清单，并额外检查：
   - 模糊词（合理、适当、灵活、等、尽量）；
   - 与上游文档的一致性（TRD 与 PRD）；
   - TRD 按适用规范逐项核对，将问题定位到接口、TD 或仓库配置。抽查 3–5 处重要的实际代码路径（不足时全查）。从正文和验证计划中检查是否有实施或验收依赖被遗漏，包括写在「上线前确认」里的事项。
   - 当前文档门禁未通过，或存在会影响范围、实现、验收、初始化复现的缺口时，结论为「需修改」。
4. 输出：

   ```
   结论：可提交审批 | 需修改
   | 级别 | 位置（章节 / 编号） | 问题 | 建议 |
   |---|---|---|---|
   ```
5. **不直接修改文档**；需修改时由 orchestrator 交回文档负责 Agent。
