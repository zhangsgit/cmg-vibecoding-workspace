---
name: init-workspace
description: 收集业务项目资料，从固定框架版本生成独立研发主工作区并作首次本地提交。用于新建项目主工作区或初始化业务项目的 PRD、TRD 工作环境。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/init-workspace/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$init-workspace <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# 初始化项目主工作区

输入：调用时附带的参数（格式：[项目名称或英文标识]）。这里初始化存放 PRD、TRD 和任务的主工作区。前后端工程在 TRD 获批后由 `$init-project` 初始化。

1. 读取已提供的信息，一次问齐尚缺的必填项。项目名称、英文标识、项目描述、产品负责人和技术负责人必填。英文标识用小写字母、数字和连字符，默认目录名为 `<英文标识>-hub`，位置为当前项目的同级目录。用户可指定其他路径，上级目录须已存在。负责人可用姓名或 Git 账号。
2. 分别收集主工作区 `origin` 和业务仓库。两者都可暂空。每个已知业务仓库登记克隆地址、默认分支、职责（前端或后端），按仓库名称登记，可登记多个。请使用不含凭证的 Git 地址。这里只写配置，不创建、克隆或推送业务仓库。
3. 确定框架源与发布版本。已有 `.vibe/framework.lock` 的工作区沿用其中的 `source` 和 `version`。从框架源仓库启动时，使用其已知的源地址和已发布的版本标签。没有已确认的版本时，先核对框架源的发布标签，选定一个确切版本。无法确认来源或标签时，请用户提供，勿用未发布的 HEAD 代替。
4. 执行前说明目标绝对路径、项目资料、框架来源与版本、仓库清单，以及会做首次本地提交。资料齐全后，在当前框架目录调用下方命令。将项目资料序列化为 JSON 写到临时文件，用标准输入传给脚本，结束后清理临时文件。
5. 脚本成功时，报告新工作区路径、版本和提交号。若 `status` 为 `exists`，报告现有工作区的位置。若目录已有其他内容或初始化未完成，原样报告原因，由用户决定换路径或处理现有目录。若 Git 提交缺少身份配置，提示用户按自己的 Git 配置方式设置后重试。进入工作区后用 `$write-prd` 开始。首次提交只落在本地，远程创建仓库或推送由用户单独指定。

```sh
python3 scripts/vibe_init_workspace.py /目标目录/order-hub \
  --source git@example.com:team/vibecoding-framework.git --version 1.1.0 \
  < /临时目录/workspace-input.json
```

```json
{
  "project": "order",
  "name": "订单管理",
  "description": "运营人员查看订单并更新处理状态。",
  "product_owner": "张三",
  "technical_owner": "李四",
  "origin": "git@example.com:team/order-hub.git",
  "repositories": [
    {"url": "git@example.com:team/order-web.git", "default_branch": "main", "role": "frontend"}
  ]
}
```

业务仓库未知时，省略 `repositories` 或传空数组。主工作区远端未知时，省略 `origin`。
