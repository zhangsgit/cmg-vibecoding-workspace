---
name: init-project
description: 按已批准的 TRD 和固定 Git 模板版本初始化新建业务空仓，验证构建并完成首次本地提交。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/init-project/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$init-project <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

输入：调用时附带的参数（格式：<TRD-ID>）

1. 读 TRD 和 [工程初始化约定](../../../standards/20-TRD规范.md)。执行 `python3 scripts/vibe.py init-project <TRD-ID> --check`，核对新建仓库清单、工程名、模板提交、构建命令和目标分支。`repos` 中其余仓库走 `$repo-sync`，无需在此阶段修改。
2. 只从已获准使用的模板仓库取代码。若模板来源、依赖安装或构建命令的信任范围未明确，先确认后再执行。预检通过后，运行 `python3 scripts/vibe.py init-project <TRD-ID>`。命令会在临时目录构建，成功后将首次提交落在配置的本地默认分支。
3. 报告各仓库的本地分支和提交号，核对首次提交内容与工作区状态。失败时说明具体仓库和原因。修正后用同一 TRD 重试。业务需求仍由 `$implement` 按任务卡交付，远程推送单独取得授权。
