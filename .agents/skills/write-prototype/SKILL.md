---
name: write-prototype
description: 产品主动发起后，根据已写完的 PRD 新建或更新单文件 HTML 交互原型。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/write-prototype/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$write-prototype <参数>` 显式调用。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $write-prototype

输入：调用时附带的参数（格式：<PRD-ID>）

1. 定位写完的 PRD，运行 `python3 scripts/vibe.py gate <PRD-ID>` 检查能否送审。PRD 可在评审中或已获批。读取项目概览、相关需求和现有原型。以 PRD 的角色、页面、流程和验收标准为依据。只有查证后仍会影响页面行为或验收的未决问题，才依照项目内的 [$grill-me](../grill-me/SKILL.md) 请产品确认。
2. 调用 `product` 子 Agent，传入 PRD 路径和版本、相关 FR、现有原型及本期改动边界。交付物固定为工作区的 `docs/prototype/index.html`，可在浏览器直接打开，无需启动服务或构建。按项目类型处理：
   - 已有 HTML 时在原文件上增量更新，沿用技术栈、导航和交互风格，保留本期范围之外的页面与行为。
   - 首次生成时按 PRD 选择界面形态。标准管理后台优先使用 [后台模板](../../../templates/prototype/admin.html)。按 PRD 启用模块，系统管理作为分组，用户、角色和菜单管理均可独立取舍。其他类型按产品场景设计页面。
   - 后台模板使用固定版本的 React 18、Arco Design 和 Babel CDN，可联网打开。管理后台的新增界面文案通过 i18n 字典维护，默认覆盖简体中文和英文，沿用已有项目的语言配置。
3. 用模拟数据演示 PRD 的关键流程及相关状态，覆盖本期验收涉及的成功、空态和失败分支。只修改原型文件，保持 PRD 内容与审批状态。发现与 PRD 冲突时，列明对应 FR 交产品确认。
4. 在浏览器打开 HTML，检查页面加载、关键交互和适用的语言切换。增量更新时抽查相邻页面。交付原型路径、对应 PRD 版本、本期覆盖的页面与流程、实际验证结果及仍待确认的事项。
