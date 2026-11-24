---
verification: Passed
verification_result: "后端 Gradle 测试和前端 pnpm 检查、测试及构建通过（示例）"
---

# TRD-001 任务清单

## TASK-001：栏目数据来源字段、推荐代理与历史兼容

---
id: TASK-001
title: 栏目数据来源字段、推荐代理与历史兼容
type: TASK
status: Done
owner: orchestrator
repos: [demo-backend]
covers: [TD-001-01, TD-001-02, TD-001-04]
blocked_by: []
commits: []
result: "新增 9 个单测，全部通过（示例）"
updated: 2026-11-16
---

### 交付行为

栏目接口返回 `dataSource`，推荐代理接口可用。后端变更范围为栏目模块、推荐代理和数据库迁移目录。

### 验收标准

- [x] 迁移脚本新增 `data_source` 列，并说明如何回滚。
- [x] 单测覆盖枚举校验、默认值、空值映射、超时和 20 条截断。
- [x] `./gradlew test` 通过。

## TASK-002：栏目渲染分发与推荐 Renderer

---
id: TASK-002
title: 栏目渲染分发与推荐 Renderer
type: TASK
status: Done
owner: orchestrator
repos: [demo-frontend]
covers: [TD-001-03]
blocked_by: []
commits: []
result: "新增 7 个组件测试，全部通过（示例）"
updated: 2026-11-16
---

### 交付行为

推荐栏目通过独立 Renderer 展示加载、正常、空和错误四种状态。前端变更范围为 `src/channel`，按 TRD 接口契约实现。

### 验收标准

- [x] Dispatcher 测试覆盖 `LAYOUT`、`EXTERNAL_RECOMMENDATION` 和未知值。
- [x] RecommendationRenderer 的四种状态和错误重试测试通过。
- [x] `pnpm lint && pnpm test && pnpm build` 通过。

