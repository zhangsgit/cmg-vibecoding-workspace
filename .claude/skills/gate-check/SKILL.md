---
name: gate-check
description: 对指定文档或任务执行门禁检查（机器检查 + 规范检查清单），说明未通过项与修复路径，通过时给出人类审批命令。进入下一阶段前使用。
argument-hint: <文档或任务 ID>
---

# /gate-check：门禁检查

输入：$ARGUMENTS

1. 运行 `python3 scripts/vibe.py gate $ARGUMENTS`。
2. 读取该文档类型对应规范的「检查清单」，补充机器无法判断的项（如目标是否可量化、异常处理是否合理）。
3. 输出：
   ```
   门禁：G3 技术评审（TRD-001）
   机器检查：✅ / ❌ 列表
   清单检查：✅ / ❌ 列表
   修复路径：每个 ❌ 由哪个 Agent / 人处理
   审批命令（全部通过时）：python3 scripts/vibe.py approve TRD-001 --by <姓名>
   ```
4. 不修改任何文件；**不执行 approve**（hooks 也会阻止）。
