---
name: test-plan
description: 基于已批准的 PRD/TRD/UXD 设计测试计划与用例（TEST 文档），每条 AC 与异常边界都有用例。TRD 批准后即可使用，可与开发并行。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/test-plan/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$test-plan <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $test-plan：测试设计

输入：调用时附带的参数（格式：<PRD-ID>）

1. PRD 必须 Approved；TRD 最好已 Approved（可获取接口与异常处理细节）。
2. 调用 `qa` 子 Agent（设计模式）：
   - 【必读】`standards/40-测试规范.md`、PRD、TRD、UXD
   - 【要求】`vibe.py new TEST --refs <PRD-ID>,<TRD-ID>`；每条 AC ≥ 1 用例；异常与边界全覆盖；结果初始「未执行」；可自动化的注明脚本位置
3. 回传后运行 `python3 scripts/vibe.py trace`，确认每个 FR 都有 TC。
4. 发现 AC 不可测或有歧义：写 TBD 交回 `$prd-write`。
