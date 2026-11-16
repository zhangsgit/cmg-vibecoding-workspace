---
name: doc-review
description: 按对应规范的检查清单评审任一正式文档（BRD/PRD/UXD/TRD/ADR/API/TEST/REL），输出分级问题清单。提交人工审批前、或人类要求 AI 预审时使用。
argument-hint: <文档 ID>
---

# /doc-review：文档预审

输入：$ARGUMENTS

1. 定位文档，读取其 `type`，加载对应规范（见 `standards/README.md`）及其「检查清单」。
2. 运行 `python3 scripts/vibe.py lint` 与 `gate <ID>`，纳入机器检查结果。
3. 逐项人工检查清单，并额外检查：
   - 模糊词（合理、适当、灵活、等、尽量）；
   - 与上游文档的一致性（PRD vs BRD、TRD vs PRD、TEST vs PRD AC）；
   - TRD 中代码事实是否可在仓库中找到（抽查 3–5 处路径）。
4. 输出：

   ```
   结论：可提交审批 | 需修改
   | 级别 | 位置（章节 / 编号） | 问题 | 建议 |
   |---|---|---|---|
   ```
5. **不直接修改文档**；需修改时由 orchestrator 交回文档负责 Agent。
