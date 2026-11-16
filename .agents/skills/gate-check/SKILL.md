---
name: gate-check
description: 对指定文档或任务执行门禁检查（机器检查 + 规范检查清单），说明未通过项与修复路径，通过时给出人类审批命令。进入下一阶段前使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/gate-check/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$gate-check <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $gate-check：门禁检查

输入：调用时附带的参数（格式：<文档或任务 ID>）

1. 运行 `python3 scripts/vibe.py gate <参数>`。
2. 读取该文档类型对应规范的「检查清单」，补充机器无法判断的项（如目标是否可量化、异常处理是否合理）。
3. 输出：
   ```
   门禁：G3 技术评审（TRD-001）
   机器检查：✅ / ❌ 列表
   清单检查：✅ / ❌ 列表
   修复路径：每个 ❌ 由哪个 Agent / 人处理
   审批命令（全部通过时）：python3 scripts/vibe.py approve TRD-001 --by <姓名>
   ```
4. 不修改任何文件；**不执行 approve**（hooks 也会阻止）。
