---
name: implement
description: 根据本地任务卡实现、验证、评审并提交代码。指定 TRD 时按依赖顺序执行任务。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/implement/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$implement <参数>` 显式调用。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $implement

输入：调用时附带的参数（格式：<TASK-ID 或 TRD-ID>）

1. 指定 TRD 时运行 `python3 scripts/vibe.py tickets <TRD-ID>`，取第一张可开工卡，每完成一张重新读取。指定 TASK 时只处理该卡。每次开工前运行 `python3 scripts/vibe.py gate <TASK-ID> --ready`，读任务、PRD、TRD 与目标仓库规则。
2. 核对每个目标仓库的当前开发分支与工作区，隔离无关改动。任务涉及 `init_repos` 中的仓库时，检查其是否已有 `$init-project` 生成的首次提交。缺少首次提交的任务先等待初始化，同一 TRD 中无需等待的迭代任务可继续。标记 `Doing`。按仓库及设计项调用负责的开发子 Agent，使用本地 [$tdd](../tdd/SKILL.md) 对确认过的行为边界测试先行，实施中运行相关测试和适用的类型检查。
3. 运行各受影响仓库的全量测试。仅暂存本任务文件，标记 `Review`，用本地 [$code-review](../code-review/SKILL.md) 评审待提交变更。按项目要求处理安全评审。修复后重新验证受影响内容，并复审更新的 diff。
4. 测试和评审通过后，在各目标仓库当前开发分支提交。提交信息使用中文并关联 TASK 与 TRD。核对各仓库的提交号后，把验证结果和提交号记录到任务卡，标记 `Done`。推送和创建 PR 另需用户授权。
5. 遇到测试、评审、仓库冲突或提交失败，保留现场，记录原因和已有提交号，标记 `Blocked`，继续处理能够独立开工且工作区不冲突的任务。恢复阻塞任务时先确认原因已解决，明确重试该卡后再恢复 `Todo`。部分仓库已提交时核对已有提交，继续未完成的仓库。
