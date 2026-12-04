## {{ID}}：{{TITLE}}

---
id: {{ID}}
title: {{TITLE_VALUE}}
type: TASK
task_schema: 3
task_kind: implementation
status: Todo
acceptance_status: Pending
owner: orchestrator
repos: []
covers: []
blocked_by: []
updated: {{DATE}}
commits: []
result: ""
---

### 交付行为

<!-- 引用已批准的需求及设计，写清范围与可用行为。repos列业务改动仓库；纯验证用verification列被测仓库，不制造业务提交。 -->

### 验收标准

#### AC-01：

- 前置条件：
- 操作：
- 预期结果：
- 验收方式：Python
- 测试入口：
- 执行命令：
<!-- 每项验收有唯一AC编号；Python入口形如acceptance/TASK-001/test_api.py#AcceptanceTest.test_ac_01。人工或内部集成需写例外原因。人工入口形如acceptance/TASK-001/manual.md#AC-01；内部集成补“内部测试入口：acceptance/TASK-001/java/FlowIT.java#FlowIT.test_ac_01”，多个用中文分号分隔。每个用例须实际编写，不能只引用Python驱动或待办。 -->

### 测试数据准备

- 数据内容：
- 初始化入口：
- 清理入口：
- 隔离方式：
- 初始化时机：
- 就绪检查：
- 执行环境：
- 准备状态：未完成
- 执行条件：待检查
<!-- 拆任务时实际编写workspace的测试和数据代码，不仅列文件名。入口形如acceptance/TASK-001/fixtures.py#prepare、#cleanup、#wait_ready。无数据时初始化/清理可写“不适用：具体原因”。准备状态为已准备/未完成/待确认，后两者不能通过prepared。环境缺少仅记执行条件受阻，另填执行受阻原因、执行恢复条件，不代表测试没写完。不得把无运行报告当未准备。 -->
<!-- 应用先迁移建表并就绪，再创建本次数据；必须启动前写入的数据单列前置步骤。用独立ID隔离，失败也清理，禁止向生产库准备数据。 -->

### 实施验证

- 单元测试命令：
<!-- 业务单元测试不执行workspace的待实现验收任务。必要内部集成保留；纯验证任务说明无需业务单测的原因。 -->

### 交付版本

- workspace：
<!-- 执行后填写验收脚本所在workspace的提交或明确代码树SHA，并逐行填写repos里的业务仓库名：被测SHA。拆任务阶段不填假版本。 -->

### 验收执行记录

<!-- 实际执行后填写：
#### RUN-01
- 执行目录：
- 执行命令：
- 执行环境：
- 执行时间：含时区的ISO时间
- 脚本版本：workspace提交或代码树SHA
- 业务仓库名：被测SHA
- 结果：通过/失败/受阻
- 证据：项目相对路径或团队HTTPS链接
- 数据清理：实际结果；未创建数据时注明
失败填原因；受阻填原因和恢复条件。同一次运行可供多个场景引用。
-->

### 逐项验收结果

#### AC-01

- 结果：待执行
- 执行记录：

### 测试变更说明

<!-- 交付时说明验收测试变化、理由及评审核对；无变化也明确说明。无需测试基线、首次失败报告或独立测试提交。 -->
