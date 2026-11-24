---
id: TRD-001
title: 栏目支持第三方推荐数据源技术方案
type: TRD
status: InReview
version: 1.0
owner: architect
approvers: []
refs: [PRD-001]
repos: [demo-backend, demo-frontend]
track: full
updated: 2026-11-16
---

# TRD-001：栏目支持第三方推荐数据源技术方案

> 示例文档：代码路径为示意，真实项目中必须来自代码调研。

## 1. 设计目标

**目标：** 栏目数据来源可配置；两种来源拥有独立的获取与渲染流程；历史栏目零迁移成本兼容。

**非目标：** 推荐结果缓存、个性化参数透传（后续迭代）。

## 2. 现状分析

- 栏目实体：`backend/src/main/java/com/example/cms/channel/Channel.java`（示意）
- 栏目查询接口：`GET /api/v1/channels/{id}`，由 `ChannelController#get` 提供（示意）
- 前端渲染入口：`frontend/src/channel/ChannelPage.tsx` 直接调用 `LayoutRenderer`（示意）

## 3. 影响范围

| 仓库 | 模块 / 目录 | 改造内容 | 关联 TD |
|---|---|---|---|
| backend | cms/channel | 新增字段、校验、接口返回 | TD-001-01, TD-001-02, TD-001-04 |
| backend | bff/recommendation | 新增推荐代理接口 | TD-001-02 |
| frontend | channel | 渲染分发、推荐 Renderer | TD-001-03 |

## 4. 总体设计

```
ChannelPage ──读取 dataSource──▶ ChannelRendererDispatcher
                                   ├─ LAYOUT ──────────────▶ LayoutRenderer（现有）
                                   └─ EXTERNAL_RECOMMENDATION ▶ RecommendationRenderer ──▶ BFF /recommendations ──▶ 推荐服务
```

关键决策见 ADR-0001（前端策略分发 vs 后端统一组装）。

## 5. 详细设计

### TD-001-01：栏目数据来源字段与校验

关联需求：FR-001

- 新增列 `data_source VARCHAR(32) NULL`，枚举 `LAYOUT | EXTERNAL_RECOMMENDATION`；
- 保存时校验枚举（BR-001），未传值写入 `LAYOUT`（BR-002）；
- 仅有 `channel:edit` 权限可修改。

### TD-001-02：按来源获取数据（BFF 推荐代理）

关联需求：FR-002, NFR-001

- 新增 `GET /api/v1/channels/{id}/recommendations`，由 BFF 调用推荐服务（TBD-001 结论）；
- 超时 3 秒，失败返回错误码 `RECOMMENDATION_UNAVAILABLE`；最多返回 20 条；
- 性能（NFR-001）：BFF 与推荐服务间使用连接池；前端在栏目信息返回后立即并行请求推荐接口，首屏 P95 目标 ≤ 1.5 秒。

### TD-001-03：前端渲染分发与推荐 Renderer

关联需求：FR-003, FR-002

- `ChannelRendererDispatcher` 依据 `dataSource` 分发；未知值渲染错误态并上报；
- `RecommendationRenderer` 处理加载 / 正常 / 空 / 错误（含重试）四种状态，不读取 Layout 配置。

### TD-001-04：历史数据兼容

关联需求：FR-004

- 接口层将 `data_source IS NULL` 映射为 `LAYOUT`；不做数据回填（扩展阶段），后续版本再评估收缩。

## 6. 接口契约

`GET /api/v1/channels/{id}` 响应新增字段：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| dataSource | String | 是 | `LAYOUT` / `EXTERNAL_RECOMMENDATION`，历史空值返回 `LAYOUT` |

`GET /api/v1/channels/{id}/recommendations`：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| items | Array | 是 | 推荐条目，最多 20 条，可为空数组 |
| items[].id | String | 是 | 内容 ID |
| items[].title | String | 是 | 标题 |

错误码：`RECOMMENDATION_UNAVAILABLE`（HTTP 503）、`CHANNEL_NOT_FOUND`（HTTP 404）。

## 7. 数据设计

```sql
ALTER TABLE channel ADD COLUMN data_source VARCHAR(32) NULL COMMENT '栏目数据来源';
```

回滚：删除列前需确认无版本读取该字段（收缩阶段处理）。

## 8. 异常处理

| 场景 | 检测位置 | 处理方式 | 用户可见行为 | 日志 / 监控 | 重试 |
|---|---|---|---|---|---|
| 推荐服务超时 | BFF | 3 秒超时，返回 503 | 错误态 + 重试按钮 | 记录 warn，指标 recommendation_timeout_total | 用户手动 |
| 推荐返回非法数据 | BFF | 校验失败返回 503 | 同上 | 记录 error 与响应摘要 | 否 |
| dataSource 未知值 | 前端 Dispatcher | 渲染错误态 | 错误态 | 前端错误上报 | 否 |

## 9. 兼容性

旧前端忽略新增字段，行为不变；新前端遇到空值按 LAYOUT（后端已映射）。

## 10. 安全设计

STRIDE 结论：推荐代理接口沿用栏目查询鉴权（S、E）；不返回用户隐私（I）；对推荐服务调用设置超时与熔断（D）。无新增高风险。

## 11. 测试设计

| 层级 | 测试要点 | 关联 TD |
|---|---|---|
| 单元 | 枚举校验、默认值、空值映射 | TD-001-01, TD-001-04 |
| 集成 / 契约 | 推荐代理超时、非法数据、20 条截断 | TD-001-02 |
| 验收 | PRD AC-001 ~ AC-005 | 全部 |

## 12. 发布与回滚

**发布顺序：** 数据库加列 → 后端 → 前端 → CMS 开放配置项。

**开关 / 灰度：** CMS 配置项受开关 `channel.recommendation.enabled` 控制，先对内部栏目开放。

**回滚步骤：** 关闭开关；已配置为推荐的栏目由运营改回 LAYOUT；后端可独立回滚（字段可空，不影响旧版本）。

## 13. 需求追踪

| 需求 | 设计项 | 目标仓库 | 说明 |
|---|---|---|---|
| FR-001 | TD-001-01 | backend | |
| FR-002 | TD-001-02, TD-001-03 | backend / frontend | |
| FR-003 | TD-001-03 | frontend | |
| FR-004 | TD-001-04 | backend | |
| NFR-001 | TD-001-02 | backend / frontend | 性能验证见 TEST-001 TC-008 |

## 14. 备选方案

| 方案 | 优点 | 缺点 | 结论 |
|---|---|---|---|
| 前端直连推荐服务 | 少一跳 | 暴露推荐服务、鉴权复杂 | 否决：安全与 TBD-001 结论 |
| 后端把推荐结果转换成 Layout 结构 | 前端无改动 | 违反 BR-004 / FR-003 独立渲染要求 | 否决 |

## 15. 待确认事项

| 编号 | 问题 | 负责人 | 状态 | 结论 |
|---|---|---|---|---|

## 变更记录

| 日期 | 版本 | 变更 | 影响 |
|---|---|---|---|
| 2026-11-16 | 1.0 | 初稿 | — |
