---
name: repo-sync
description: 按 config/repositories.yaml 克隆或同步代码仓库、检查工作区状态、为代码生成准备分支。开始技术调研或开发前、仓库不在本地或不是最新时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/repo-sync/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$repo-sync <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $repo-sync：代码仓库同步

输入：调用时附带的参数（格式：[仓库名，如 my-project-server] [TRD-ID]）

1. `topology: monorepo` 时跳过（代码在 `apps/`）。已知 TRD 时先核对 `init_repos`，将未初始化的新建项交给 `$init-project`，仅同步本次迭代的仓库或已完成初始化的仓库。在 macOS 上先按 [$macos-environment](../macos-environment/SKILL.md) 的 `all` 模式检查 Python 和 Git。检查通过后执行 `python3 scripts/vibe.py repos sync [仓库名]`：
   - 缺失的仓库按 `config/repositories.yaml` 克隆到 `repos/<仓库名>`；
   - 已存在且干净的仓库 fetch 后按上游快进；**有未提交改动的只 fetch 并报告**，不要 stash / reset；
   - 输出中出现 ❌ 或「已分叉」：停止并把原文报告给人类。
2. 指定了 TRD-ID 时，按 [Git 协作规范的开工分支规则](../../../standards/33-Git协作规范.md#21-开工分支)准备分支：用户指定的开发分支优先，否则复用本 TRD 的已有分支；缺少时从更新后的默认分支创建，例如 `feature/TRD-001-channel-query`。同一 TRD 的任务共用该分支，恢复任务沿用记录中的分支，不每次重新创建。未提交改动影响切换、分支归属不明或基线无法更新时，报告并暂停受影响仓库。`$implement` 开工前仍须核对实际分支；monorepo 由 `$implement` 在代码所在仓库完成此检查。
3. 技术调研可直接读取同步后的代码。
4. 检查仓库根目录是否有 `AGENTS.md`；没有则提醒人类基于 `templates/repo/AGENTS.md` 补充（这是开发 Agent 的技术栈细则来源）。
5. 执行 `python3 scripts/vibe.py repos status`，把表格输出给人类。

禁止：`reset --hard`、`clean`、强推、删除分支。
