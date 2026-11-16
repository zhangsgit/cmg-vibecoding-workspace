---
name: repo-sync
description: 按 config/repositories.yaml 克隆或同步代码仓库、检查工作区状态、为任务创建分支。开始技术调研或开发前、仓库不在本地或不是最新时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/repo-sync/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$repo-sync <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $repo-sync：代码仓库同步

输入：调用时附带的参数（格式：[仓库键，如 backend] [TASK-ID]）

1. 读 `config/repositories.yaml`（`topology: monorepo` 时跳过，代码在 `apps/`）。
2. 对目标仓库（未指定则全部非 optional 仓库）：
   - 不存在 `local_path`：`git clone <url> <local_path>`；
   - 已存在：`git -C <path> status --short` —— **有未提交改动则停止并报告**，不要 stash / reset；
   - 干净：`git -C <path> fetch --prune`，切到 `default_branch` 并 `git pull --ff-only`。
3. 指定了 TASK-ID：在对应 `repo` 仓库创建分支 `feature/TASK-xxx-<slug>`（bugfix / hotfix 按 `33-Git协作规范.md` 前缀）；已存在则切换过去。
4. 检查仓库根目录是否有 `AGENTS.md`；没有则提醒人类基于 `templates/repo/AGENTS.md` 补充（这是开发 Agent 的技术栈细则来源）。
5. 输出每个仓库：路径、当前分支、最新 commit、是否干净。

禁止：`reset --hard`、`clean`、强推、删除分支。
