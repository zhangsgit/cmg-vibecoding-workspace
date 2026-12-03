## {{ID}}：{{TITLE}}

---
id: {{ID}}
title: {{TITLE_VALUE}}
type: TASK
task_schema: 2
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

<!-- 写清完成后哪项行为可用、本项负责的范围；跨仓库时说明职责。引用已批准 TRD 和必要契约。纯验证任务改 task_kind 为 verification，repos 列被测仓库，不强制业务提交。 -->

### 验收标准

<!-- 每条写 - [ ] AC-01 条件、操作及可观察预期，编号在任务内唯一。勾选仅表示验收通过。拆任务时同时填 plans，不要求此时生成全部可执行代码。 -->

### 验收记录

<!-- 唯一 json acceptance 块为机器检查入口，详细字段和完整示例见 standards/30-任务拆解规范.md。 -->
<!-- plans 每项包含 id、method(unit/integration/browser/manual/check)、entry、command、data、cleanup、environment、baseline。数据写创建/隔离/提交/清理入口，无需数据写原因。 -->
<!-- baselines 先保留空，实施前补 id、kind(new/existing/manual)、repo、commit(自动化)或 reference(人工)、first_result、report。首次预期失败写 reason，受阻写 reason/recovery。新增测试及夹具单独提交；已有覆盖引用既有提交，不伪造历史。 -->
<!-- runs 每项为 id、directory、command、executed_at(含时区)、versions(仓库:树或提交SHA)、result、report(相对路径或团队链接)。失败写 reason，受阻再写 recovery。results 每项 id、status、run，与验收标准一一对应；可复用运行记录。 -->
<!-- delivery_versions 记录最终交付内容SHA；test_changes 写基线后测试修改、原因和评审核对，无变化明确说明。受阻保留原因与恢复条件，不标通过、不阻塞其他工作。 -->
```json acceptance
{
  "plans": [],
  "baselines": [],
  "runs": [],
  "results": [],
  "delivery_versions": {},
  "test_changes": ""
}
```
