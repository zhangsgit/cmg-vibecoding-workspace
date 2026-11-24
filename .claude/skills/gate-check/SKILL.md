---
name: gate-check
description: 检查 PRD、TRD 或任务卡的门禁，说明未通过项和处理方式。
argument-hint: <PRD-ID、TRD-ID 或 TASK-ID>
---

# /gate-check：门禁检查

输入：$ARGUMENTS

1. 运行 `python3 scripts/vibe.py gate $ARGUMENTS`。检查能否进入下一步时加 `--ready`。
2. 按对应规范核对机器无法判断的内容，给出结论、阻塞项和处理人。PRD 或 TRD 可以送审时转述脚本输出的人工审批命令。任务卡报告前置任务和是否可实施。
