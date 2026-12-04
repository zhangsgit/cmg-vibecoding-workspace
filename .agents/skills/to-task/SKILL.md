---
name: to-task
description: 把已批准的 TRD 拆成任务，并在 workspace 准备独立 Python 验收脚本及数据创建、清理代码。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/to-task/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$to-task <参数>` 显式调用。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $to-task

输入：调用时附带的参数（格式：<TRD-ID>）

1. 运行 `python3 scripts/vibe.py gate <TRD-ID> --ready`。读取 PRD、TRD、[任务拆解规范](../../../standards/30-任务拆解规范.md)和现有任务清单，核对实际契约及已有测试工具。发现与已批准方案冲突时停止受影响部分，按上游变更流程处理，不反向按现有实现决定预期。
2. 按可独立验收的行为切分，确定 TD、目标仓库、前置依赖以及带编号的前置条件、操作和预期结果。一个任务包含业务实现与适用验证，可以跨仓库；不按技术层机械拆分。纯验证任务声明 `task_kind: verification`，不制造业务代码提交。
3. 串行运行 `python3 scripts/vibe.py new TASK --title "<标题>" --refs <TRD-ID>` 分配编号，按当前模板写入 `tasks/<TRD-ID>-tasks.md`。新任务使用 `task_schema: 3` 和 Markdown 正文，不再填写验收 JSON 或测试基线。已有 Done 保留原文；旧格式未完成任务恢复实施前补齐新格式，不伪造先行测试或历史运行结果。
4. 拆解阶段实际在 workspace 的 `acceptance/<TASK-ID>/` 编写 Python 验收脚本、数据初始化和清理代码，已有脚本充分覆盖时直接引用。优先沿用现有 Python 工具，不擅自增加依赖。只通过实际功能入口验证被验收动作；数据夹具可以通过已有管理接口或隔离测试库准备前置条件。脚本不进入业务仓库的默认编译或 `mvn test`。不能用空函数、恒真断言、仅列文件名或无条件跳过表示准备完成。
5. 写清数据内容、创建与清理入口、隔离方式、唯一标识和并行或串行约束。默认顺序为隔离库、应用正常迁移和基础数据、服务就绪检查、创建场景数据、验收、finally清理；启动前必须存在的数据安排显式前置步骤。夹具先检查目标为允许的隔离测试环境，禁止向生产或开发共享库准备数据。凭证仅通过环境提供，不进入脚本、样例或报告。
6. 真实浏览器、第三方和需要内部故障注入的场景，分别编写实际Markdown人工步骤或提前完成必要内部集成用例及数据/故障夹具。内部代码可放workspace并由Python复制到临时业务副本显式执行；不改生产代码、白名单或默认单测来准备验收。每个AC用“内部测试入口”关联实际.java/.py文件#类.方法；人工入口关联.md#AC-01。驱动和待办说明不能代替用例。缺测试退回拆解补齐，规则/工具/契约未确认记待确认，第三方/容器/权限缺少只记执行条件受阻。
7. 运行 `python3 scripts/vibe.py tickets <TRD-ID>` 检查覆盖和依赖，对各任务运行 `task-check <TASK-ID> --phase plan`，准备完成的任务再运行 `task-check <TASK-ID> --phase prepared`。后者核对准备状态、Python/Java内部用例、夹具及人工步骤文件，拒绝缺文件/方法、明显空壳或禁用；不导入或执行测试。Java用例另在拆解阶段做隔离副本编译，编译和静态通过均不等于业务验收通过。评审核对场景、断言和数据安全后交付任务文档及脚本，明确可开工与受阻项目。无需独立测试提交或首次失败结果。用户可用 `$implement <TRD-ID>` 采用清单连续执行，或指定单项。
