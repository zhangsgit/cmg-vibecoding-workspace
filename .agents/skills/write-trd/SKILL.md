---
name: write-trd
description: 基于已批准的 PRD 起草新建、迭代或混合 TRD，明确各仓库的实施与验证。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/write-trd/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$write-trd <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $write-trd

输入：调用时附带的参数（格式：<PRD-ID 或 TRD-ID>）

1. 运行 `python3 scripts/vibe.py gate <PRD-ID> --ready`。修改已批准的 TRD 时，由人类先重新打开文档。
2. 读 TRD 规范和 `config/repositories.yaml`，逐仓库确认新建或迭代。迭代仓库缺少本地代码时执行 `$repo-sync <仓库名>`，核对现有技术栈、实际代码和仓库规则。新建仓库检查已配置的目标空仓、可信模板及其固定提交、工程名、技术栈、默认分支和构建命令。调用 `architect` 子 Agent 写明这些依据、设计项、实施顺序和验证要点。`repos` 列出全部目标，`init_repos` 只列 `仓库名@模板提交` 的新建项。同一 TRD 可包含两种仓库。

   起草时先从 PRD、项目规范和实际代码查证。常规实现细节由 AI 按仓库惯例决定，必要时在 TRD 中写明假设。查证后，只有仍需用户拍板且会影响交付的事项，例如跨仓库接口、数据兼容或验收范围，才按项目内的 [$grill-me](../grill-me/SKILL.md) 提问。每轮集中问前提已明确的关键问题，写清要决定什么、不同选择的影响、推荐方案及理由。关键决定明确后继续起草。

3. 涉及鉴权、个人信息、资金、上传、第三方集成或新依赖时，调用 `security` 子 Agent 检查设计。把确认结果落实到 TRD。
4. 运行 `python3 scripts/vibe.py gate <TRD-ID>`，通过后把文档交给技术负责人使用 `$trd-review <TRD-ID>`。获批后可用 `$to-tickets <TRD-ID>`，新建仓库在实现其任务前用 `$init-project <TRD-ID>` 准备。
