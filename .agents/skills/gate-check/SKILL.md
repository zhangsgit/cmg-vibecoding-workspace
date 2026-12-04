---
name: gate-check
description: 检查 PRD、TRD 或任务的门禁，说明未通过项和处理方式。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/gate-check/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$gate-check <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $gate-check：门禁检查

输入：调用时附带的参数（格式：<PRD-ID、TRD-ID 或 TASK-ID>）

1. 运行 `python3 scripts/vibe.py gate <参数>`。检查能否进入下一步时加 `--ready`。
2. 按对应规范核对机器无法判断的内容，给出结论、阻塞项和处理人。PRD 或 TRD 可以送审时转述脚本输出的人工审批命令。任务报告前置任务和是否可实施。

任务prepared核对实际Python/Java内部用例及夹具和Markdown人工步骤。驱动存在而被调用例缺失仍失败；未完成/待确认退回拆解，第三方/权限受阻仅记执行条件，不把未运行当未准备。
