# 示例：栏目支持第三方推荐数据源（端到端）

本示例用于回查旧版 TASK、ADR 和 TEST 的兼容行为。新需求按 [默认流程](../../standards/00-流程总纲.md) 交付。

演示一个 full 轨道需求从 PRD 到测试的完整制品链，以及**人类审批**环节。

## 制品

| 阶段 | 文档 | 初始状态 |
|---|---|---|
| P1 需求 | `docs/prd/PRD-001-channel-data-source.md` | InReview |
| P3 方案 | `docs/trd/TRD-001-channel-data-source.md`、`docs/adr/ADR-0001-frontend-render-dispatch.md` | InReview |
| P4/P5 任务 | `tasks/TASK-001-backend-data-source.md`、`tasks/TASK-002-frontend-dispatch.md` | Done |
| P6 验证 | `docs/testing/TEST-001-channel-data-source.md` | InReview |

文档故意停在 `InReview`：AI 不能把文档改为 Approved（hooks 会拦截），审批必须由人执行。

## 体验审批流程（在控制面仓库根目录执行）

```bash
E=examples/channel-recommendation

python3 scripts/vibe.py --root $E gate TRD-001       # ❌ 上游 PRD 未批准 —— 门禁按阶段生效
python3 scripts/vibe.py --root $E approve PRD-001 --by 产品负责人
python3 scripts/vibe.py --root $E approve TRD-001 --by 技术负责人
python3 scripts/vibe.py --root $E approve ADR-0001 --by 技术负责人
python3 scripts/vibe.py --root $E approve TEST-001 --by QA负责人
python3 scripts/vibe.py --root $E trace               # 完整追踪矩阵
python3 scripts/vibe.py --root $E status
```

想恢复初始状态：`python3 scripts/vibe.py --root $E reopen PRD-001 --reason "演示"`（会把版本号 +0.1），或用 git 还原。
