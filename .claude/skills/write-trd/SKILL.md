---
name: write-trd
description: 基于已批准的 PRD 起草新建、迭代或混合 TRD，明确各仓库的实施与验证。
argument-hint: <PRD-ID 或 TRD-ID>
---

# /write-trd

输入：$ARGUMENTS

1. 运行 `python3 scripts/vibe.py gate <PRD-ID> --ready`。修改已批准的 TRD 时，由人类先重新打开文档。
2. 读 TRD 规范和 `config/repositories.yaml`，逐仓库确认新建或迭代。目标仓库尚未登记时，根据 PRD、用户提供的 GitHub 地址和项目上下文拟定登记项；不要代替用户创建 GitHub 远端仓库。新仓库若要参考示例，只使用用户明确指出的工程，不要自行搜索。没有示例时，按 PRD 自主拟定技术栈、版本、结构、关键依赖及构建验证方案。把仓库名、URL、类型、技术方案、默认分支、安装/构建命令和示例来源（如有）一起展示，请用户先确认方案；只对会影响交付的未知事项提问。

   用户确认方案后，再写入新增的 `config/repositories.yaml` 项，展示实际变更并等待用户再次确认；确认后才继续起草 TRD 和运行门禁。技术栈、构建命令等依据或假设写入 TRD。迭代仓库缺少本地代码时执行 `/repo-sync <仓库名>`，核对现有技术栈、实际代码和仓库规则；新仓库记录目标空仓、示例工程或 AI 设计方案及验证命令。调用 `architect` 子 Agent 写明设计项、实施顺序和验证要点。`repos` 列出全部目标，`init_repos` 列出新建仓库名；旧格式 `仓库名@模板提交` 继续兼容。同一 TRD 可包含两种仓库。

   起草时先从 PRD、项目规范和实际代码查证。常规实现细节由 AI 按仓库惯例决定，必要时在 TRD 中写明假设。查证后，只有仍需用户拍板且会影响交付的事项，例如跨仓库接口、数据兼容或验收范围，才按项目内的 [/grill-me](../grill-me/SKILL.md) 提问。每轮集中问前提已明确的关键问题，写清要决定什么、不同选择的影响、推荐方案及理由。关键决定明确后继续起草。

3. 涉及鉴权、个人信息、资金、上传、第三方集成或新依赖时，调用 `security` 子 Agent 检查设计。把确认结果落实到 TRD。
4. 运行 `python3 scripts/vibe.py gate <TRD-ID>`，通过后把文档交给技术负责人使用 `/trd-review <TRD-ID>`。获批后可用 `/to-tickets <TRD-ID>`，新建仓库在实现其任务前用 `/init-project <TRD-ID>` 准备。
