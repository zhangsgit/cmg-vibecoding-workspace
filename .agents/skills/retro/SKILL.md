---
name: retro
description: 组织复盘（RETRO）：收集交付与 AI 协作数据、分析问题根因、制定改进项，并把经验回灌到规范、模板、Agent 与 Skill。需求上线后、事故后或迭代结束时使用（P9）。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/retro/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$retro <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $retro：复盘与知识回灌（P9）

输入：调用时附带的参数（格式：<需求跟踪 TASK-ID | INC-ID | 迭代名>）

1. 收集数据：
   - 相关文档的变更记录（reopen 次数）、TBD 数量与关闭情况；
   - 任务卡实现报告中的「偏差」「阻塞」；
   - code-reviewer 意见、BUG、INC；
   - 人类提供的业务指标与 DORA 数据。
2. `python3 scripts/vibe.py new RETRO --title "..." --refs <相关文档>`，按 `standards/60-复盘与度量规范.md` 填写；对每个问题做 5 Whys。
3. 与人类讨论结论（无责原则），确定改进项负责人与截止日期。
4. **知识回灌**：对每个改进项判断回灌位置（规范 / 模板 / Agent / Skill / 项目知识 / 仓库 AGENTS.md），起草具体修改，列给人类确认后再修改文件。
5. 回灌修改通过 PR 提交，由人类评审合入。
