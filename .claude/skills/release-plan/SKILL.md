---
name: release-plan
description: 编写发布计划（REL）：发布内容、顺序步骤、验证指标、回滚方案与风险，并检查 G7 门禁。QA 签收后准备上线时使用（P7）。
argument-hint: <TEST-ID> [TRD-ID]
---

# /release-plan：发布（P7）

输入：$ARGUMENTS

1. TEST 必须 Approved（hotfix 轨道可例外，但需在 REL 风险中写明并事后补测）。
2. 调用 `sre` 子 Agent：
   - 【必读】`standards/50-发布规范.md`、`51-运维与可观测性规范.md`、TEST、TRD「发布与回滚」、各任务实现报告
   - 【要求】`vibe.py new REL --refs <TEST-ID>,<TRD-ID>`；步骤含执行人与检查点；回滚可执行
3. 必要时调用 `security` 做发布前安全清单检查。
4. `python3 scripts/vibe.py gate <REL-ID>`。
5. 提示发布负责人审批：`python3 scripts/vibe.py approve REL-xxx --by <姓名>`。
6. **发布由人类执行**；Agent 可在发布过程中协助核对检查点与指标。
7. 发布完成后：跟踪任务卡记录上线时间；提醒 1–2 周后执行 `/retro`。
