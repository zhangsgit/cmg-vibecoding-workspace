# ZBCN Multi\-Agent AI 研发协作架构与规范

# ZBCN Multi-Agent AI 研发协作架构与规范

**文档版本：** 1.0  
**文档状态：** Draft  
**适用范围：** ZBCN 项目所有角色 Agent 及研发人员!

---

# 一、建设目标

## 1.1 建设背景

随着 AI 编程能力的发展，希望将 AI 引入整个研发流程，而不仅仅是辅助编写代码。

建立一套多角色、多 Agent 的研发协作体系，让产品、架构、前端、后端、QA 等角色拥有各自独立的 AI 助手，同时能够共享项目背景、业务需求、技术设计和任务产出。

解决以下问题：

1. 不同角色的 AI 缺少统一的项目背景。
2. 不同 Agent 对业务需求的理解可能不一致。
3. 产品需求与技术设计之间容易出现信息丢失。
4. 技术设计与实际代码实现之间容易出现偏差。
5. 前后端使用独立代码仓库，跨仓库协作成本较高。
6. 各角色与 AI 的讨论结果难以沉淀和复用。
7. 缺少统一的需求追踪和交付验收机制。

## 1.2 建设目标

建立一套基于 GitHub + Codex Multi-Agent 的 AI 研发协作体系。

核心目标：

- 一个项目管理仓库，统一管理项目知识和协作规范。
- 多个独立代码仓库，分别管理前端、后端和 QA 代码。
- 一个项目协调 Agent，负责跨角色、跨仓库的任务协调。
- 多个专业 Agent，分别负责产品、架构、前端、后端和 QA 工作。
- 一套统一的 PRD、TRD、API、测试规范。
- 一套从需求到代码、测试的完整追踪机制。

## 1.3 核心原则

| 原则 | 说明 |
| --- | --- |
| 统一项目上下文 | 所有 Agent 遵循同一套项目背景和规则 |
| 仓库独立管理 | 前端、后端、QA 各自拥有独立 GitHub 仓库 |
| 角色职责分离 | 不同 Agent 只负责自己职责范围内的工作 |
| 标准化交付 | 所有阶段必须按照统一文档规范交付 |
| 需求可追踪 | PRD、TRD、代码、测试之间建立关联 |
| 禁止主观猜测 | 不明确的信息必须提出问题，不得自行补充业务规则 |
| 人工审核把关 | 关键业务和技术决策需要经过授权审核 |

---

# 二、整体架构

## 2.1 GitHub 仓库设计

采用一个项目管理仓库 + 多个独立业务代码仓库的模式。

```
GitHub Organization
│
├── zbcn
│   └── 项目管理仓库
│
├── zbcn-frontend
│   └── 前端代码仓库
│
├── zbcn-backend
│   └── 后端代码仓库
│
└── zbcn-qa
    └── QA 测试仓库（可选）
```

### zbcn：项目管理仓库

负责：

- 项目背景和共享知识库。
- Agent 角色及协作规则。
- PRD、TRD、ADR 等设计文档。
- API 契约和测试规范。
- 跨仓库任务协调。
- Git 仓库管理规则。
- 各阶段交付物和追踪记录。

不存放前后端业务代码。

### zbcn-frontend：前端代码仓库

负责：

- 前端业务代码。
- 前端组件和公共模块。
- 前端单元测试。
- 前端构建和发布。

### zbcn-backend：后端代码仓库

负责：

- 后端业务代码。
- API 实现。
- 数据库变更。
- 后端单元测试。
- 后端构建和发布。

### zbcn-qa：QA 测试仓库

负责：

- 测试用例。
- 自动化测试脚本。
- 集成测试。
- 测试报告。

初期也可以将 QA 资产放在 zbcn 项目管理仓库中，等规模扩大后再独立。

---

# 三、项目管理仓库目录设计

## 3.1 zbcn 仓库

```
zbcn/
│
├── AGENTS.md                         # 全局 AI 协作规则
│
├── .github/
│   ├── CODEOWNERS                    # 各目录代码责任人
│   ├── PULL_REQUEST_TEMPLATE.md      # PR 模板
│   └── workflows/                    # 自动化检查流程
│
├── .codex/
│   ├── config.toml                   # Codex 项目配置
│   │
│   ├── agents/                       # 专业 Agent 定义
│   │   ├── project-manager.toml      # 项目协调 Agent
│   │   ├── product-agent.toml        # 产品 Agent
│   │   ├── architect-agent.toml      # 架构 Agent
│   │   ├── frontend-agent.toml       # 前端 Agent
│   │   ├── backend-agent.toml        # 后端 Agent
│   │   └── qa-agent.toml             # QA Agent
│   │
│   └── skills/                       # 专业工作技能
│       ├── 项目管理/
│       ├── 仓库管理/
│       ├── PRD 编写/
│       ├── PRD 审核/
│       ├── TRD 编写/
│       ├── TRD 审核/
│       ├── 代码实现/
│       └── 质量验收/
│
├── standards/                        # 全局研发规范
│   ├── README.md                     # 规范索引
│   ├── PRD 规范.md
│   ├── TRD 规范.md
│   ├── API 接口规范.md
│   ├── 数据库设计规范.md
│   ├── 编码规范.md
│   ├── 测试规范.md
│   └── Git 协作规范.md
│
├── templates/                        # 标准文档模板
│   ├── PRD 模板.md
│   ├── TRD 模板.md
│   ├── ADR 模板.md
│   ├── 测试用例模板.md
│   └── 交付报告模板.md
│
├── config/                           # 项目配置
│   └── repositories.yaml             # 代码仓库清单
│
├── docs/                             # 项目共享知识库
│   ├── project-overview.md           # 项目背景
│   ├── architecture.md               # 总体架构
│   │
│   ├── requirements/                 # 产品需求文档
│   │   └── PRD-001/
│   │
│   ├── technical-design/             # 技术设计文档
│   │   └── TRD-001/
│   │
│   ├── decisions/                    # 架构决策记录
│   │
│   ├── api/                          # API 契约
│   │
│   ├── collaboration/                # 跨角色协作记录
│   │
│   └── testing/                      # 测试计划和测试报告
│
├── tasks/                            # 项目任务管理
│   ├── backlog/
│   ├── in-progress/
│   └── completed/
│
└── tools/                            # 项目管理工具
    └── repository-manager/
        ├── clone.sh                  # 克隆仓库
        ├── sync.sh                   # 同步仓库
        ├── checkout.sh               # 创建或切换分支
        ├── status.sh                 # 检查仓库状态
        └── create-pr.sh              # 创建 PR
```

说明：

1. 目录名称采用英文，目录注释采用中文。
2. 所有 AI 规则和文档内容使用中文。
3. `.codex/agents/` 和 `.codex/skills/` 是建议的组织方式，实际配置文件格式和加载路径以当前 Codex 版本支持的项目级配置为准。
4. AGENTS.md 是项目规则入口，不能仅依赖 Agent 配置文件传递所有规范。
5. 不同角色的 Agent 通过共享仓库中的文档获得统一上下文。

## 3.2 本地工作区结构

不同 Git 仓库在本地采用同级目录，不进行嵌套。

```
workspace/
│
├── zbcn/                    # 项目管理仓库
│
├── zbcn-frontend/           # 前端代码仓库
│
├── zbcn-backend/            # 后端代码仓库
│
└── zbcn-qa/                 # QA 测试仓库
```

每个目录都是独立 Git 仓库。

Project Manager Agent 根据任务需要，动态 Clone、Fetch 和同步相关仓库。

---

# 四、Multi-Agent 角色设计

## 4.1 Agent 角色

| Agent | 职责 | 主要产出 |
| --- | --- | --- |
| Project Manager Agent | 项目协调、任务分配、仓库管理 | 任务计划、进度汇总 |
| Product Agent | 业务需求分析 | PRD |
| Architect Agent | 系统架构和技术设计 | TRD、ADR |
| Frontend Agent | 前端实现 | 前端代码、单元测试 |
| Backend Agent | 后端实现 | 后端代码、单元测试 |
| QA Agent | 测试和质量验证 | 测试用例、测试报告 |

## 4.2 Project Manager Agent

作为项目协调中心，负责：

### 项目管理

- 读取项目整体背景。
- 理解当前任务目标。
- 识别任务涉及的角色。
- 拆分任务并分配给对应 Agent。
- 跟踪各阶段进度。
- 汇总最终交付结果。

### 仓库管理

- 读取 repositories.yaml。
- 根据任务识别需要使用的仓库。
- 按需 Clone 仓库。
- 检查本地工作区。
- Fetch 最新代码。
- 创建和管理工作分支。
- 检查代码变更范围。
- 协助创建 Pull Request。

### 上下文管理

- 读取项目共享知识库。
- 获取其他角色已经批准的文档。
- 将重要讨论结果沉淀到项目文档。
- 更新任务状态。
- 建立跨仓库依赖关系。

注意：Project Manager 负责协调，不代表它拥有所有仓库的无限制写入和合并权限。代码审核、分支保护和最终合并仍由 GitHub 权限机制控制。

## 4.3 专业 Agent 职责边界

### Product Agent

负责业务需求。

不负责：

- 数据库表结构设计。
- Java 类设计。
- API 具体实现。
- 代码实现。

### Architect Agent

负责技术设计。

必须：

- 阅读已经批准的 PRD。
- 调研真实代码仓库。
- 识别现有模块和技术约束。
- 设计跨仓库交互。
- 输出 TRD。

不允许：

- 自行改变已经批准的业务规则。
- 假设代码仓库中存在未经验证的类或接口。

### Frontend Agent

负责前端代码实现。

必须：

- 阅读批准的 PRD 和 TRD。
- 阅读前端仓库自身的 AGENTS.md。
- 遵循 API 契约。
- 编写必要的单元测试。
- 提交实现报告。

### Backend Agent

负责后端代码实现。

必须：

- 阅读批准的 PRD 和 TRD。
- 阅读后端仓库自身的 AGENTS.md。
- 遵循数据库及 API 设计规范。
- 编写必要的单元测试。
- 提交实现报告。

### QA Agent

负责测试和质量验证。

必须：

- 阅读批准的 PRD 和 TRD。
- 根据验收标准生成测试用例。
- 验证前后端实际行为。
- 追踪需求覆盖情况。
- 输出测试报告。

---

# 五、PRD 规范

## 5.1 PRD 定位

PRD 是产品需求的唯一正式描述。

回答以下问题：

- 为什么要做？
- 谁使用？
- 在什么场景下使用？
- 用户需要完成什么操作？
- 系统应该表现出什么行为？
- 有哪些业务规则？
- 如何判断功能完成？

PRD 关注 What 和 Why，不关注 How。

不应该在 PRD 中定义：

- Java 类如何设计。
- 数据库表如何设计。
- 使用什么设计模式。
- 前端组件如何组织。
- 具体 API 的技术实现。

## 5.2 PRD 必须包含的章节

| 章节 | 必填 | 说明 |
| --- | --- | --- |
| 基本信息 | 是 | 编号、名称、版本、状态 |
| 背景与目标 | 是 | 业务背景和目标 |
| 角色与场景 | 是 | 使用角色及场景 |
| 功能范围 | 是 | In Scope / Out of Scope |
| 功能需求 | 是 | 具体功能行为 |
| 业务规则 | 是 | 条件、限制和约束 |
| 异常场景 | 是 | 异常及边界情况 |
| 验收标准 | 是 | 可验证的验收条件 |
| 非功能需求 | 视情况 | 性能、安全、兼容性 |
| 依赖与风险 | 是 | 外部系统及依赖 |

## 5.3 PRD 编写规则

### 规则一：每条需求必须有唯一编号

例如：

- FR-001：栏目数据来源配置。
- FR-002：栏目数据获取。
- FR-003：栏目独立渲染。
- FR-004：历史栏目兼容。

非功能需求使用 NFR 编号：

- NFR-001：接口响应时间。
- NFR-002：系统可用性。

### 规则二：需求必须描述明确行为

不推荐：

> 系统支持灵活的栏目数据展示。

推荐：

> FR-001：管理员可以将栏目数据来源设置为 Layout 或 External Recommendation。

### 规则三：业务规则必须可判断

不推荐：

> 推荐数据加载失败时，系统需要合理处理。

推荐：

> BR-001：推荐接口请求失败时，前端展示产品定义的错误状态，不得静默展示 Layout 内容作为替代。

### 规则四：每项需求必须有验收标准

统一采用 Given / When / Then：

```
Given：栏目数据来源配置为 External Recommendation

When：用户访问该栏目

Then：前端进入推荐内容渲染流程
And：不使用 Layout 配置渲染栏目内容
```

### 规则五：明确异常及边界场景

必须检查：

- 数据为空。
- 数据加载失败。
- 配置缺失。
- 配置非法。
- 网络超时。
- 用户重复操作。
- 权限不足。
- 历史数据兼容。

不适用的场景允许标记 N/A，但必须说明原因。

### 规则六：不确定事项必须标记 TBD

Agent 不允许自行推断业务规则。

例如：

- TBD-001：第三方推荐接口由哪个服务调用？
- TBD-002：接口超时后如何处理？
- TBD-003：推荐数据为空时展示什么状态？

必须由对应负责人确认。

---

# 六、PRD Demo

## PRD-001：栏目支持第三方推荐数据源

### 6.1 基本信息

| 属性 | 内容 |
| --- | --- |
| ID | PRD-001 |
| 名称 | 栏目支持第三方推荐数据源 |
| 模块 | CMS / Channel Management |
| 版本 | 1.0 |
| 状态 | Approved |
| 优先级 | High |

### 6.2 背景与目标

当前栏目内容主要通过 Layout 配置进行组织和渲染。

部分栏目需要直接调用第三方推荐服务获取数据，并由前端独立渲染，不依赖 CMS Layout。

本次需求需要扩展栏目数据来源配置，使栏目能够选择不同的数据提供方式。

### 6.3 角色与场景

角色一：CMS 管理员。

管理员在 CMS 创建或编辑栏目时，选择栏目数据来源。

角色二：最终用户。

用户访问栏目时，前端根据栏目数据来源选择对应的数据获取和渲染逻辑。

### 6.4 功能范围

In Scope：

- CMS 增加栏目数据来源类型。
- 支持 Layout 数据来源。
- 支持 External Recommendation 数据来源。
- 前端根据数据来源选择渲染策略。

Out of Scope：

- 第三方推荐算法。
- 第三方推荐服务内部逻辑。
- 推荐内容排序算法。
- 第三方推荐服务后台管理。

### 6.5 功能需求

#### FR-001：栏目数据来源配置

CMS 管理员可以为栏目设置数据来源。

支持以下类型：

| 类型 ID | 类型名称 | 说明 |
| --- | --- | --- |
| LAYOUT | Layout | 使用 CMS Layout 配置 |
| EXTERNAL\_RECOMMENDATION | External Recommendation | 使用第三方推荐数据源 |

新建栏目时，默认数据来源为 LAYOUT。

#### FR-002：栏目数据获取

当栏目数据来源为：

- LAYOUT：按照现有 Layout 机制获取数据。
- EXTERNAL\_RECOMMENDATION：按照对应的第三方推荐业务流程获取数据。

#### FR-003：栏目渲染

当栏目数据来源为：

- LAYOUT：使用现有 Layout Renderer。
- EXTERNAL\_RECOMMENDATION：使用独立推荐内容 Renderer，不依赖 Layout Renderer。

#### FR-004：历史栏目兼容

历史栏目没有配置数据来源时，按照 LAYOUT 处理。

### 6.6 业务规则

| ID | 规则 |
| --- | --- |
| BR-001 | 栏目数据来源必须有明确值 |
| BR-002 | 新建栏目默认使用 LAYOUT |
| BR-003 | 历史空值按照 LAYOUT 处理 |
| BR-004 | EXTERNAL\_RECOMMENDATION 不依赖 Layout 配置 |

### 6.7 验收标准

AC-001：默认数据来源

Given：管理员新建栏目。

When：未手动选择数据来源。

Then：数据来源默认设置为 LAYOUT。

AC-002：Layout 栏目

Given：栏目数据来源为 LAYOUT。

When：用户访问栏目。

Then：系统按照现有 Layout 机制获取和渲染数据。

AC-003：第三方推荐栏目

Given：栏目数据来源为 EXTERNAL\_RECOMMENDATION。

When：用户访问栏目。

Then：前端进入独立推荐内容渲染流程。

And：不依赖 Layout Renderer。

AC-004：历史栏目兼容

Given：历史栏目没有数据来源字段。

When：用户访问栏目。

Then：系统按照 LAYOUT 处理。

### 6.8 待确认事项

- TBD-001：第三方推荐接口由哪个服务负责调用？
- TBD-002：第三方推荐接口请求和响应结构是什么？
- TBD-003：推荐内容加载失败时如何处理？
- TBD-004：推荐栏目是否需要分页和刷新？

以上事项必须由产品负责人确认，不能由开发 Agent 自行决定。

---

# 七、TRD 规范

## 7.1 TRD 定位

TRD 是技术实现的唯一正式设计依据。

TRD 负责将 PRD 转换为可执行的技术方案。

回答以下问题：

- 哪些仓库需要修改？
- 哪些模块需要修改？
- 每个模块具体负责什么？
- 前后端如何交互？
- API 输入输出是什么？
- 数据库如何设计？
- 异常如何处理？
- 如何保证历史兼容？
- 如何测试和发布？

TRD 关注 How。

TRD 不得修改已经批准的 PRD 业务规则。

如果技术设计发现 PRD 存在问题，必须退回 Product Agent 确认。

## 7.2 TRD 必须包含的章节

| 章节 | 必填 | 说明 |
| --- | --- | --- |
| 基本信息 | 是 | TRD 编号、关联 PRD |
| 设计目标 | 是 | 技术改造目标 |
| 影响范围 | 是 | 仓库、模块和文件范围 |
| 现状分析 | 是 | 当前代码和架构 |
| 总体设计 | 是 | 系统架构和模块关系 |
| 详细设计 | 是 | 前后端实现细节 |
| API 契约 | 视情况 | 请求、响应、错误码 |
| 数据库设计 | 视情况 | 表结构、字段和索引 |
| 流程设计 | 是 | 时序和状态变化 |
| 异常处理 | 是 | 错误、超时、降级 |
| 兼容性设计 | 是 | 历史数据和旧版本 |
| 非功能设计 | 视情况 | 性能、安全、可靠性 |
| 测试设计 | 是 | 单元、集成和验收 |
| 发布与回滚 | 是 | 发布步骤和回滚策略 |
| 需求追踪 | 是 | PRD 与 TRD 对应关系 |

## 7.3 TRD 编写规则

### 规则一：必须关联 PRD

每一项技术设计必须关联一个或多个 FR / NFR。

例如：

```
FR-001
  └── TRD-001-01：CMS 增加 data_source 字段

FR-002
  └── TRD-001-02：增加数据来源处理逻辑

FR-003
  └── TRD-001-03：Frontend 增加渲染分发机制

FR-004
  └── TRD-001-04：历史数据兼容处理
```

### 规则二：必须调研真实代码仓库

Architect Agent 必须先读取相关代码，再输出具体技术设计。

不允许凭空假设：

- 已有类名。
- 已有接口。
- 数据库字段。
- 代码目录。
- 现有业务流程。

无法确认的内容必须标记为 TBD。

### 规则三：API 必须有完整契约

必须定义：

- 接口路径。
- 请求方法。
- 请求参数。
- 响应字段。
- 字段类型。
- 是否必填。
- 默认值。
- 错误码。
- 兼容策略。
- 请求响应示例。

复杂接口建议使用 OpenAPI 文件作为机器可校验的正式契约。

### 规则四：模块职责必须明确

不推荐：

> 前端根据类型处理。

推荐：

> Channel Renderer 负责读取栏目数据来源，并根据数据来源将渲染任务分发至 Layout Renderer 或 Recommendation Renderer。两个 Renderer 分别负责自己的内容渲染，不允许 Recommendation Renderer 依赖 Layout 配置。

### 规则五：异常处理必须有明确策略

不允许只写：

> 接口失败时进行异常处理。

必须说明：

- 错误场景。
- 错误检测位置。
- 处理方式。
- 用户可见行为。
- 日志和监控要求。
- 是否允许重试。

### 规则六：关键内容缺失时禁止实现

如果 TRD 缺少关键内容：

- API 契约。
- 数据字段定义。
- 状态转换规则。
- 核心异常处理。
- 跨仓库依赖。

开发 Agent 必须停止受影响部分的实现，并提出问题。

---

# 八、TRD Demo

## TRD-001：栏目支持第三方推荐数据源技术设计

### 8.1 基本信息

| 属性 | 内容 |
| --- | --- |
| ID | TRD-001 |
| 关联 PRD | PRD-001 |
| 版本 | 1.0 |
| 状态 | Draft |
| 负责角色 | Architect Agent |
| 目标仓库 | zbcn-frontend / zbcn-backend |

### 8.2 设计目标

实现栏目数据来源分发机制：

- 保留现有 Layout 渲染机制。
- 增加 External Recommendation 渲染机制。
- 不破坏历史栏目。
- 不同数据来源拥有独立的数据获取和渲染流程。

### 8.3 影响范围

| 仓库 | 模块 | 改造内容 |
| --- | --- | --- |
| zbcn-backend | CMS Channel | 增加数据来源配置 |
| zbcn-backend | Channel API | 返回数据来源字段 |
| zbcn-frontend | Channel Renderer | 增加渲染策略分发 |
| zbcn-frontend | Recommendation | 增加推荐内容独立渲染模块 |
| zbcn-qa | Test Cases | 增加数据来源测试用例 |

具体类名和文件路径必须在代码仓库调研后确定。

### 8.4 数据设计

CMS 栏目增加字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| data\_source | VARCHAR(32) | 栏目数据来源 |

枚举：

```
LAYOUT
EXTERNAL_RECOMMENDATION
```

默认值：

```
LAYOUT
```

历史数据兼容：

```
data_source IS NULL
    → 按照 LAYOUT 处理
```

数据库是否使用物理 DEFAULT、是否需要历史数据回填，需要结合现有数据库版本和 ORM 实现确认。

### 8.5 后端设计

后端负责：

1. 保存栏目数据来源。
2. 校验数据来源枚举值。
3. 查询栏目时返回 data\_source。
4. 对历史空值提供兼容处理。

后端不负责：

- 第三方推荐内容的前端展示。
- Layout 与 Recommendation 的前端渲染决策。

### 8.6 前端设计

新增栏目渲染分发逻辑：

```
Channel
   │
   ▼
读取 data_source
   │
   ├── LAYOUT
   │      │
   │      ▼
   │   Layout Renderer
   │
   └── EXTERNAL_RECOMMENDATION
          │
          ▼
      Recommendation Renderer
```

设计要求：

- 保留现有 Layout Renderer。
- 增加独立 Recommendation Renderer。
- 两种渲染方式职责隔离。
- Recommendation Renderer 不依赖 Layout 配置。
- 未知数据来源必须有明确错误处理。

### 8.7 API 契约

栏目接口示例：

```json
{
  "id": 1001,
  "name": "Recommended",
  "data_source": "EXTERNAL_RECOMMENDATION"
}
```

字段定义：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| id | Long | 是 | 栏目 ID |
| name | String | 是 | 栏目名称 |
| data\_source | String | 是 | 数据来源 |

兼容要求：

- 新接口返回明确的数据来源。
- 历史数据空值在接口层映射为 LAYOUT。

注意：第三方推荐接口的 URL、请求参数、响应 Schema 和鉴权方式尚未确定，不得直接生成对应的调用代码。

### 8.8 异常处理

| 场景 | 处理要求 |
| --- | --- |
| data\_source 为空 | 按 LAYOUT 兼容 |
| data\_source 为未知枚举 | 明确报错，不静默降级 |
| 推荐接口超时 | 按待确认的产品错误策略处理 |
| 推荐接口返回空数据 | 按待确认的空状态策略处理 |
| 推荐接口返回非法数据 | 进行数据校验并记录错误 |

### 8.9 测试设计

| 测试 ID | 场景 | 预期结果 |
| --- | --- | --- |
| TC-001 | LAYOUT 栏目 | 使用 Layout Renderer |
| TC-002 | EXTERNAL\_RECOMMENDATION 栏目 | 使用 Recommendation Renderer |
| TC-003 | 历史栏目空值 | 兼容为 LAYOUT |
| TC-004 | 未知数据来源 | 明确错误处理 |
| TC-005 | 推荐接口超时 | 符合确认后的错误策略 |
| TC-006 | 推荐接口返回空数据 | 符合确认后的空状态策略 |

### 8.10 发布与回滚

发布：

1. 后端先支持新字段及历史兼容。
2. 前端发布支持两种数据来源的版本。
3. CMS 开放新数据来源配置。
4. 选择测试栏目验证。
5. 逐步开放使用。

回滚：

- CMS 停止配置新数据来源。
- 已配置推荐来源的栏目按照预先定义的兼容方案处理。
- 不允许回滚后端版本导致新字段被旧版本错误解析。

具体回滚动作需结合实际版本兼容能力确认。

### 8.11 需求追踪

| PRD 需求 | TRD 设计 | 目标仓库 | 验证 |
| --- | --- | --- | --- |
| FR-001 | 数据来源配置 | Backend | TC-001 |
| FR-002 | 数据获取分发 | Frontend / Backend | TC-002 |
| FR-003 | 独立 Renderer | Frontend | TC-002 |
| FR-004 | 历史数据兼容 | Backend / Frontend | TC-003 |

### 8.12 待确认事项

- TBD-001：第三方推荐接口定义。
- TBD-002：接口超时处理。
- TBD-003：推荐内容空状态。
- TBD-004：是否支持分页。

上述内容确认后，TRD 才能进入 Approved 状态。

---

# 九、PRD → TRD → Code → QA 标准工作流

## 9.1 整体流程

```
业务需求
   │
   ▼
Product Agent
   │
   ▼
PRD Draft
   │
   ▼
PRD Review
   │
   ├── 不通过 → 返回 Product Agent 修改
   │
   ▼
PRD Approved
   │
   ▼
Architect Agent
   │
   ├── 调研前端代码仓库
   ├── 调研后端代码仓库
   ├── 分析跨仓库依赖
   └── 设计技术方案
   │
   ▼
TRD Draft
   │
   ▼
TRD Review
   │
   ├── 不通过 → 返回 Architect Agent 修改
   │
   ▼
TRD Approved
   │
   ├───────────────┐
   ▼               ▼
Frontend Agent   Backend Agent
   │               │
   ▼               ▼
Frontend PR      Backend PR
   │               │
   └───────┬───────┘
           │
           ▼
        QA Agent
           │
           ▼
      测试用例执行
           │
           ▼
       QA Report
           │
           ▼
       验收完成
```

## 9.2 阶段门禁

| 阶段 | 负责人 | 输出 | 通过条件 |
| --- | --- | --- | --- |
| 需求分析 | Product Agent | PRD | 业务需求完整 |
| 需求审核 | Product Owner | Approved PRD | 业务确认 |
| 技术设计 | Architect Agent | TRD | 技术方案完整 |
| 技术审核 | Technical Reviewer | Approved TRD | 技术方案确认 |
| 代码实现 | Frontend / Backend Agent | Code + PR | 符合 TRD |
| 质量验证 | QA Agent | Test Report | 满足 PRD 验收条件 |

重要原则：

- PRD 编写者不能自行批准全部业务需求。
- TRD 编写者不能自行批准所有关键技术设计。
- 代码 Agent 不能自行改变已批准的需求。
- QA 必须独立验证最终结果。

---

# 十、需求追踪机制

## 10.1 Traceability Matrix

每个需求必须建立完整的追踪关系。

```
PRD
 │
 ├── FR-001
 │      │
 │      └── TRD-001-01
 │              │
 │              ├── Backend Implementation
 │              └── TC-001
 │
 ├── FR-002
 │      │
 │      └── TRD-001-02
 │              │
 │              ├── Frontend Implementation
 │              ├── Backend Implementation
 │              └── TC-002
 │
 └── FR-003
        │
        └── TRD-001-03
                │
                ├── Frontend Implementation
                └── TC-003
```

## 10.2 追踪矩阵示例

| 需求 ID | PRD | TRD | Frontend | Backend | QA |
| --- | --- | --- | --- | --- | --- |
| FR-001 | 完成 | 完成 | N/A | 完成 | 通过 |
| FR-002 | 完成 | 完成 | 完成 | 完成 | 待测 |
| FR-003 | 完成 | 完成 | 开发中 | N/A | 未开始 |
| FR-004 | 完成 | 完成 | 完成 | 完成 | 通过 |

要求：

- 每个 FR 必须有对应技术设计，或者明确标记 N/A 并说明原因。
- 每个 TRD 设计必须有实现结果。
- 每个 FR 必须有测试覆盖。
- 未完成的需求不得标记为整体交付完成。

---

# 十一、Agent 全局规则

以下规则写入 zbcn/AGENTS.md，作为所有 Agent 的统一约束。

## 11.1 通用规则

1. 所有 Agent 必须优先读取项目背景和全局规范。
2. 所有需求必须具有唯一 ID。
3. 所有技术设计必须关联 PRD。
4. 所有代码实现必须关联 TRD。
5. 所有测试用例必须关联需求 ID。
6. 不允许自行补充未经确认的业务规则。
7. 不允许假设代码仓库中存在未经验证的类、方法和接口。
8. 不明确的信息必须标记 TBD。
9. 发现文档与实际代码不一致时，必须报告差异。
10. 发现需求与技术设计冲突时，必须停止受影响部分并提出问题。

## 11.2 Product Agent 规则

1. 必须阅读 PRD 规范。
2. 必须使用标准 PRD 模板。
3. 必须明确业务背景和目标。
4. 必须为每项需求分配唯一 ID。
5. 必须提供业务规则和验收标准。
6. 不允许将技术实现方案当作业务需求。
7. 必须识别未确认事项。

## 11.3 Architect Agent 规则

1. 必须阅读已经批准的 PRD。
2. 必须阅读 TRD 规范。
3. 必须调研实际前端和后端代码仓库。
4. 必须识别跨仓库依赖。
5. 必须为每项 FR 建立技术设计映射。
6. 必须提供完整 API 契约。
7. 必须考虑历史数据和兼容性。
8. 不允许自行修改业务规则。
9. 不允许用假设代替代码调研。
10. 关键技术信息不完整时不得将 TRD 标记为 Approved。

## 11.4 Frontend / Backend Agent 规则

1. 必须读取 Approved PRD 和 Approved TRD。
2. 必须读取目标仓库自身的 AGENTS.md。
3. 必须遵循对应编码规范。
4. 必须遵循 API 契约。
5. 不允许擅自改变业务规则。
6. 不允许擅自修改跨仓库接口。
7. 必须编写必要的测试。
8. 必须报告与 TRD 不一致的地方。
9. 必须关联对应 FR / TRD 编号提交代码。
10. 必须通过 Pull Request 交付。

## 11.5 QA Agent 规则

1. 必须读取 Approved PRD 和 Approved TRD。
2. 必须覆盖所有适用的 FR 和 NFR。
3. 必须验证业务验收标准。
4. 必须验证异常和边界场景。
5. 必须记录实际结果和预期结果。
6. 必须提供需求覆盖率。
7. 未通过的测试必须关联缺陷。
8. 不允许仅根据开发自测结果判断通过。

---

# 十二、Git 仓库协作规范

## 12.1 仓库配置

config/repositories.yaml：

```
project: zbcn

repositories:
  frontend:
    name: zbcn-frontend
    url: git@github.com:your-org/zbcn-frontend.git
    branch: main
    local_path: ../zbcn-frontend

  backend:
    name: zbcn-backend
    url: git@github.com:your-org/zbcn-backend.git
    branch: main
    local_path: ../zbcn-backend

  qa:
    name: zbcn-qa
    url: git@github.com:your-org/zbcn-qa.git
    branch: main
    local_path: ../zbcn-qa
```

## 12.2 按需拉取

Project Manager Agent 根据任务识别需要的代码仓库。

示例：

前端任务：

```
读取 zbcn 项目背景和 PRD
        │
        ▼
Clone / Sync zbcn-frontend
        │
        ▼
分配 Frontend Agent
        │
        ▼
提交 Frontend PR
```

后端任务：

```
读取 zbcn 项目背景和 TRD
        │
        ▼
Clone / Sync zbcn-backend
        │
        ▼
分配 Backend Agent
        │
        ▼
提交 Backend PR
```

联合开发：

```
读取 PRD 和 TRD
        │
        ▼
Sync Frontend + Backend
        │
        ├── Frontend Agent
        │
        └── Backend Agent
                 │
                 ▼
              QA Agent
                 │
                 ▼
             联合验收
```

## 12.3 分支规范

建议：

```
feature/PRD-001-channel-data-source
bugfix/BUG-001-channel-render-error
hotfix/HOTFIX-001-api-error
```

不同仓库独立创建分支。

## 12.4 提交规范

建议采用 Conventional Commits 风格：

```
feat(channel): add external recommendation source

fix(channel): handle legacy data source

test(channel): add recommendation renderer tests

docs(channel): update technical design
```

提交信息应关联 PRD / TRD 编号。

## 12.5 GitHub 权限和审核

- main 分支禁止直接 Push。
- 必须通过 Pull Request。
- 必须通过 CI 检查。
- 关键目录配置 CODEOWNERS。
- 关键分支启用 GitHub Rulesets。
- Agent 不得绕过审核流程自行合并。

---

# 十三、AI 对话和共享上下文管理

不同角色与 AI 的原始对话不应被当成唯一项目知识来源。

真正需要共享的是经过整理、确认的项目知识和决策。

建议将上下文分成三层：

| 层级 | 内容 | 管理方式 |
| --- | --- | --- |
| 项目级上下文 | 项目背景、架构、技术规范 | zbcn/docs |
| 任务级上下文 | PRD、TRD、任务进度、问题 | zbcn/tasks |
| 对话级上下文 | 各角色与 AI 的讨论过程 | 各自 Codex 会话 |

工作规则：

1. AI 对话可以独立。
2. 有价值的结论必须沉淀到共享文档。
3. 业务决策进入 PRD。
4. 技术决策进入 TRD 或 ADR。
5. 跨角色交接进入任务记录。
6. 未确认的讨论不能自动成为正式规范。
7. 文档变更必须通过 Git 版本管理。

这样，即使某个 Agent 的会话无法被其他成员直接访问，其他 Agent 仍然可以通过共享仓库获得正式上下文。

---

# 十四、实施阶段规划

建议分阶段建设，不要一开始就建设完整的 Agent 自动化平台。

## Phase 1：规范体系建设

目标：先统一文档和交付规则。

完成：

- zbcn 管理仓库。
- AGENTS.md。
- PRD 规范。
- TRD 规范。
- PRD / TRD 模板。
- Git 协作规范。

## Phase 2：角色 Agent 建设

目标：让不同角色能够按照统一规范工作。

完成：

- Product Agent。
- Architect Agent。
- Frontend Agent。
- Backend Agent。
- QA Agent。

先采用人工分配任务的方式。

## Phase 3：Project Manager Agent

目标：实现项目级协调。

完成：

- 仓库识别。
- 按需 Clone / Sync。
- 分支管理。
- 任务分配。
- 交付物汇总。
- PR 状态跟踪。

## Phase 4：自动化协作

目标：实现跨角色任务自动流转。

完成：

- PRD 自动审核。
- TRD 自动检查。
- 需求追踪矩阵自动生成。
- 代码变更与 TRD 对比。
- 测试覆盖率检查。
- 跨仓库交付报告。

---

# 十五、最终架构总结

ZBCN 采用：

**Project Control Plane + Multi-Agent + Multi-Repository**

其中：

- zbcn 是项目控制中心，负责统一管理项目知识、Agent 规则和协作流程。
- zbcn-frontend、zbcn-backend、zbcn-qa 分别管理独立业务代码和测试资产。
- Project Manager Agent 负责项目协调、仓库管理和跨角色任务交接。
- Product、Architect、Frontend、Backend、QA Agent 分别负责专业工作。
- PRD 是业务需求的正式依据。
- TRD 是技术实现的正式依据。
- GitHub 是代码和正式文档的版本管理中心。
- PRD、TRD、Code、QA 通过需求 ID 建立完整追踪关系。

最终形成：

```
项目背景与共享知识
        │
        ▼
   Product Agent
        │
        ▼
       PRD
        │
        ▼
  Architect Agent
        │
        ▼
       TRD
        │
        ▼
 ┌──────┴──────┐
 ▼             ▼
Frontend     Backend
 Agent        Agent
 │             │
 ▼             ▼
Frontend     Backend
 Repository  Repository
 └──────┬──────┘
        │
        ▼
     QA Agent
        │
        ▼
     测试报告
        │
        ▼
     最终验收
```

**最终目标：不是让多个 AI 分别完成自己的工作，而是让多个专业 Agent 在统一的项目知识、统一的规范和统一的交付协议下协同完成一个完整的软件项目。**
