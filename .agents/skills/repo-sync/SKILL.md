---
name: repo-sync
description: 按 config/repositories.yaml 克隆或同步代码仓库、检查工作区状态、为任务创建分支。开始技术调研或开发前、仓库不在本地或不是最新时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/repo-sync/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$repo-sync <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $repo-sync：代码仓库同步

输入：调用时附带的参数（格式：[仓库键，如 backend] [TASK-ID]）

1. `topology: monorepo` 时跳过（代码在 `apps/`）。否则执行 `python3 scripts/vibe.py repos sync [仓库键]`：
   - 缺失的仓库按 `config/repositories.yaml` 克隆到 `local_path`（默认 `repos/<键>`）；
   - 已存在且干净的仓库 fetch 后按上游快进；**有未提交改动的只 fetch 并报告**，不要 stash / reset；
   - 输出中出现 ❌ 或「已分叉」：停止并把原文报告给人类。
2. 需要从主干开始新任务时：`git -C <path> switch <default_branch>` 后再执行一次 `repos sync <键>`。
3. 指定了 TASK-ID：在对应 `repo` 仓库创建分支 `feature/TASK-xxx-<slug>`（bugfix / hotfix 按 `33-Git协作规范.md` 前缀）；已存在则切换过去。
4. 检查仓库根目录是否有 `AGENTS.md`；没有则提醒人类基于 `templates/repo/AGENTS.md` 补充（这是开发 Agent 的技术栈细则来源）。
5. 执行 `python3 scripts/vibe.py repos status`，把表格输出给人类。

禁止：`reset --hard`、`clean`、强推、删除分支。
