---
name: test-run
description: 执行 TEST 文档中的测试用例，记录实际结果与证据，登记缺陷，产出质量结论并检查 G6 门禁。开发任务合并到测试环境后使用（P6）。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/test-run/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$test-run <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $test-run：测试执行与签收（P6）

输入：调用时附带的参数（格式：<TEST-ID>）

1. 确认相关 TASK 均为 Done（或已部署到测试环境），记录被测版本 / commit。
2. 调用 `qa` 子 Agent（执行模式）：逐条执行用例，记录实际结果与证据；失败登记 BUG。
3. 对每个 BUG：询问人类是否立即修复 → 是则走 bugfix：`vibe.py new TASK --refs BUG-xxx`（track: bugfix）并 `$implement`，修复后回到本步骤回归。
4. 运行 `python3 scripts/vibe.py gate <TEST-ID>` 与 `trace --write`。
5. 门禁通过 → 提示 QA 负责人签收：`python3 scripts/vibe.py approve TEST-xxx --by <姓名>`。
   存在已接受的遗留缺陷时，在 TEST「结论」中列明并由产品负责人确认。
