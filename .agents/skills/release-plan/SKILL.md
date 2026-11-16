---
name: release-plan
description: 编写发布计划（REL）：发布内容、顺序步骤、验证指标、回滚方案与风险，并检查 G7 门禁。QA 签收后准备上线时使用（P7）。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/release-plan/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$release-plan <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $release-plan：发布（P7）

输入：调用时附带的参数（格式：<TEST-ID> [TRD-ID]）

1. TEST 必须 Approved（hotfix 轨道可例外，但需在 REL 风险中写明并事后补测）。
2. 调用 `sre` 子 Agent：
   - 【必读】`standards/50-发布规范.md`、`51-运维与可观测性规范.md`、TEST、TRD「发布与回滚」、各任务实现报告
   - 【要求】`vibe.py new REL --refs <TEST-ID>,<TRD-ID>`；步骤含执行人与检查点；回滚可执行
3. 必要时调用 `security` 做发布前安全清单检查。
4. 锁定版本：`python3 scripts/vibe.py repos lock --release <REL-ID>`（要求各仓库干净、提交已推送；失败则把原因报告给人类），在 REL「发布内容」中引用 `repos.lock`。
5. `python3 scripts/vibe.py gate <REL-ID>`。
6. 提示发布负责人审批：`python3 scripts/vibe.py approve REL-xxx --by <姓名>`，并提示人类在 hub 提交 `repos.lock` 后打发布 tag。
7. **发布由人类执行**；Agent 可在发布过程中协助核对检查点与指标。
8. 发布完成后：跟踪任务卡记录上线时间；提醒 1–2 周后执行 `$retro`。
