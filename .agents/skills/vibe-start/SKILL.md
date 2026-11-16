---
name: vibe-start
description: 研发流程入口。接收一个新需求 / 缺陷 / 事故 / 预研，判定流程轨道（full/lite/bugfix/hotfix/spike），建立任务卡并给出分阶段路线图。用户提出任何新的开发诉求时首先使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/vibe-start/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$vibe-start <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $vibe-start：接收需求并规划路线

输入：调用时附带的参数（格式：<需求、缺陷或事故描述>）

## 步骤

1. **加载上下文**：读 `AGENTS.md`、`docs/project/overview.md`、`standards/00-流程总纲.md`；运行 `python3 scripts/vibe.py status`。
   - 若 `docs/project/overview.md` 不存在或仍是模板：先引导人类补全项目概览（可基于 `templates/project-overview.md`），这是所有 Agent 的共同上下文。
2. **理解诉求**：用自己的话复述：要什么、给谁、为什么。缺少关键事实时，**一次只问一个问题**。
3. **查重与关联**：搜索 `docs/` 与 `tasks/` 是否已有相关 PRD / TRD / BUG，避免重复立项。
4. **判定轨道**：按 `00-流程总纲.md` 第 3 节判定条件，写出判定理由；拿不准时选更重的轨道并说明。
5. **建立跟踪任务卡**：
   ```bash
   python3 scripts/vibe.py new TASK --title "<需求名>：总体跟踪"
   ```
   在任务卡中填写：`track`、目标、路线图（下方格式）、`repo: hub`。
6. **输出路线图**给人类确认：

   ```
   轨道：full（理由：跨前后端仓库 + 新增业务规则）
   路线：
   P0 立项   BRD   product      → 审批人：业务负责人   （功能迭代可跳过）
   P1 需求   PRD   product      → 审批人：产品负责人
   P2 设计   UXD   ux-designer  → 审批人：设计负责人   （无 UI 则 N/A）
   P3 方案   TRD   architect    → 审批人：技术负责人
   P4 拆解   TASK  orchestrator → 审批人：技术负责人
   P5 开发   PR    *-dev        → 代码 Owner
   P6 验证   TEST  qa           → QA 负责人
   P7 发布   REL   sre          → 发布负责人
   P9 复盘   RETRO orchestrator
   下一步：$prd-write（或 $brd-write）
   ```
7. 人类确认后，进入第一个阶段对应的 Skill。

## 原则

- 不在本步骤写任何业务代码。
- hotfix：先止血（交给 sre 给出回滚 / 降级建议），再补流程。
- spike：明确时间盒与要回答的问题，产出写入 ADR 或 TRD 附录。
