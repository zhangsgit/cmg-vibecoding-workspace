---
name: test-plan
description: 基于已批准的 PRD/TRD/UXD 设计测试计划与用例（TEST 文档），每条 AC 与异常边界都有用例。TRD 批准后即可使用，可与开发并行。
argument-hint: <PRD-ID>
---

# /test-plan：测试设计

输入：$ARGUMENTS

1. PRD 必须 Approved；TRD 最好已 Approved（可获取接口与异常处理细节）。
2. 调用 `qa` 子 Agent（设计模式）：
   - 【必读】`standards/40-测试规范.md`、PRD、TRD、UXD
   - 【要求】`vibe.py new TEST --refs <PRD-ID>,<TRD-ID>`；每条 AC ≥ 1 用例；异常与边界全覆盖；结果初始「未执行」；可自动化的注明脚本位置
3. 回传后运行 `python3 scripts/vibe.py trace`，确认每个 FR 都有 TC。
4. 发现 AC 不可测或有歧义：写 TBD 交回 `/prd-write`。
