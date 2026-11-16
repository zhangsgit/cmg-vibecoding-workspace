---
name: vibe-status
description: 汇总项目当前进度：各阶段文档状态、待人工审批、未关闭 TBD、进行中 / 阻塞任务、未关闭缺陷、追踪缺口，并给出下一步建议。用户问"现在到哪了""下一步做什么"时使用。
---

# /vibe-status：项目状态与下一步

## 步骤

1. 运行：
   ```bash
   python3 scripts/vibe.py status
   python3 scripts/vibe.py lint
   python3 scripts/vibe.py trace
   ```
2. 汇总为一份简报（≤ 25 行）：
   - **待人类处理**（最优先）：待审批文档 + 审批命令；需人类回答的 TBD（按影响排序）。
   - **进行中**：Doing / Review / Blocked 任务及阻塞原因。
   - **质量**：lint 问题数、追踪矩阵中的缺口（无设计 / 无任务 / 无用例 / 未通过）。
   - **下一步建议**：1–3 条，指明使用哪个 Skill。
3. 不修改任何文件。
