---
name: init-project
description: 按已批准的 TRD，从用户指定的示例工程或已确认的 AI 设计初始化业务空仓，验证构建并完成首次本地提交。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/init-project/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$init-project <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

输入：调用时附带的参数（格式：<TRD-ID>）

1. 读已批准的 TRD 和 [工程初始化约定](../../../standards/20-TRD规范.md)。只使用 TRD 或用户明确指定的示例工程；不要自行搜索示例。用户给出 Git 地址时只读取该地址，记录实际使用的提交号；本地示例若属于 Git 仓库也记录当前提交号。若示例工作区有未提交改动，先询问是否纳入。
2. 有示例时，检查它的结构和约定，再准备只包含适用脚手架与已确认需求的工程源目录；排除无关业务模块、数据、凭据和 `.git`。没有示例时，按已确认的技术方案生成基础工程文件。为每个新仓库准备独立的本地工程源目录；不要把源目录放进目标仓库目录。
3. 逐个新仓库执行 `python3 scripts/vibe.py init-project <TRD-ID> --check --source-dir <仓库名>=<工程源目录>`，核对仓库配置、工程名、技术栈、构建命令、目标分支和空仓状态。使用既有 Git 模板提交的仓库可不传 `--source-dir`。`repos` 中其余仓库走 `$repo-sync`，无需在此阶段修改。
4. 确认示例来源和构建命令的信任范围后，运行 `python3 scripts/vibe.py init-project <TRD-ID> --source-dir <仓库名>=<工程源目录>`。初始化器会在临时目录复制工程源、运行安装和构建命令；都成功后才在配置的本地默认分支创建首次提交。目标远端必须为空。
5. 报告各仓库的本地分支、首次提交号、工程源摘要和验证结果，检查工作区状态。失败时说明仓库和原因；目标仓库保持未初始化，修正后可用同一 TRD 重试。业务需求由 `$implement` 按任务文档交付，远程推送单独取得授权。
