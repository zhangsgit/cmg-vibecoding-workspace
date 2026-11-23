---
id: TASK-001
title: 后端：栏目数据来源字段、推荐代理与历史兼容
type: TASK
status: Done
owner: orchestrator
assignee: backend-dev
refs: [TRD-001]
covers: [TD-001-01, TD-001-02, TD-001-04]
track: full
repo: demo-backend
updated: 2026-11-16
---

# TASK-001：后端：栏目数据来源字段、推荐代理与历史兼容

## 1. 目标

栏目接口返回 `dataSource`，推荐代理接口可用。

## 2. 输入文档

- docs/trd/TRD-001-channel-data-source.md（TD-001-01 / 02 / 04、接口契约、数据设计）
- repos/demo-backend/AGENTS.md

## 3. 范围

**允许修改：** backend 的 cms/channel、bff/recommendation、数据库迁移目录。

**不得修改：** 接口契约字段命名；其他模块。

## 4. 验收标准

- [x] 迁移脚本新增 `data_source` 列，附回滚说明
- [x] 单测覆盖：枚举校验、默认值、空值映射、超时、20 条截断
- [x] `./gradlew test` 通过

## 5. 依赖

- 无

## 6. 进展记录

| 时间 | 进展 |
|---|---|
| 2026-11-16 | 完成并提交 PR（示例） |

## 7. 阻塞

- 无

## 8. 实现报告

- 完成的 TD：TD-001-01, TD-001-02, TD-001-04
- 修改文件：（示例）
- 测试：新增 9 个单测，全部通过（示例）
- 自检命令与结果：lint / test / build 通过（示例）
- 与 TRD 偏差：无
- 遗留问题：无
- PR：（示例）
