---
name: code-review
description: 对待提交代码或已有变更分别核对仓库编码规范和任务验收标准。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/code-review/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$code-review <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $code-review

输入：调用时附带的参数（格式：<TASK-ID 或 TRD-ID> [Git 比较基准]）

1. 固定仓库、任务范围和 diff。实施时读取与任务范围一致的 `git diff --cached`，确认没有遗漏的未暂存任务文件。指定基准时先验证该 Git 引用，再用 `git diff <基准>...HEAD`。
2. 调用 `code-reviewer` 子 Agent 分别检查两方面。规范评审读取仓库规则，检查正确性、边界、契约、安全和可维护性。验收评审按任务文档中的对应任务、PRD 和 TRD 核查交付行为、覆盖范围及测试。逐项评审时核对相关单测和必要检查的实际结果。
3. 涉及鉴权、个人信息、资金、上传、第三方集成或新依赖时，调用 `security` 子 Agent。按「规范」「验收」分别报告问题、位置和验证结果。阻塞项消除后再确认可以提交。
