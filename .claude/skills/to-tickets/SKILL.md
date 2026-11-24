---
name: to-tickets
description: 把已批准的 TRD 拆成可独立验证的任务卡，确认后写入本地 tasks 目录。
disable-model-invocation: true
argument-hint: <TRD-ID>
---

# /to-tickets

输入：$ARGUMENTS

1. 运行 `python3 scripts/vibe.py gate <TRD-ID> --ready`。读取 TRD、PRD、任务拆解规范和相关现有任务卡。门禁失败时先解决上游问题。
2. 按可独立演示的行为切分。一个任务包含实现与测试，可跨仓库。为每张卡确定 TD、仓库、验收和必须先完成的任务。大范围机械迁移按「先兼容、再迁移、最后清理」编排。
3. 先展示编号草案、交付行为、仓库与阻塞依赖，确认粒度和依赖关系。用户确认后再分配 TASK ID 和写文件。
4. 串行用 `python3 scripts/vibe.py new TASK --title "<标题>" --refs <TRD-ID>` 创建独立任务卡，填写 `repos`、`covers`、`blocked_by`、交付行为和验收标准。先建前置任务。已有卡先复用，凭同一草案重试时补齐原卡，防止重复。
5. 运行 `python3 scripts/vibe.py tickets <TRD-ID>` 并修正校验问题。交付任务卡和可开工列表，然后可用 `/implement <TASK-ID 或 TRD-ID>`。
