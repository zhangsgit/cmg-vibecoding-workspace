---
name: implement
description: 执行一个或多个就绪的开发任务：检查 DoR、同步仓库、分派给前端或后端开发 Agent、收集实现报告、触发代码评审。开发阶段（P5）使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/implement/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$implement <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $implement：开发（P5）

输入：调用时附带的参数（格式：<TASK-ID> [TASK-ID ...]）

1. 对每个任务：`python3 scripts/vibe.py gate TASK-xxx`；未通过 → 报告缺什么，停止该任务。
2. 检查依赖任务是否 Done；未完成的放到后面。
3. `$repo-sync <repo> TASK-xxx` 准备分支。
4. 按任务卡 `repo`（仓库名）在 `config/repositories.yaml` 中的 `owner_agent` 调用对应子 Agent（通常是 `frontend-dev` 或 `backend-dev`；与任务卡 `assignee` 不一致时停下问人类），分派消息：
   ```
   【任务】TASK-xxx：<标题>
   【目标】完成 covers 中的 TD，交付 PR 与实现报告
   【必读】tasks/TASK-xxx.md；<TRD/API/UXD 路径>；standards/31-编码规范.md；repos/<仓库名>/AGENTS.md
   【边界】只修改 repos/<仓库名>；不得修改契约与业务规则
   【回传】状态 / 产出 / 摘要 / 验证 / 偏差 / 阻塞
   ```
   互不依赖、不同仓库的任务可并行分派；同一仓库同一文件区域的任务串行。
5. 收到回传：
   - 阻塞 → 任务卡 `Blocked`，把问题带给人类或回退 architect；
   - 有偏差 → 交 architect 判断是否需要改 TRD（需人类 reopen）；
   - 完成 → 调用 `code-reviewer` 子 Agent 评审；涉及安全面时再调 `security`。
6. 评审「需修改」→ 带着意见重新分派给原开发 Agent（最多 2 轮，仍不通过则请人类介入）。
7. 评审通过 → 提示代码 Owner 人工评审并合并 PR（Agent 不合并）；合并后任务卡状态改为 `Done`。
8. `python3 scripts/vibe.py trace --write` 更新追踪矩阵。
