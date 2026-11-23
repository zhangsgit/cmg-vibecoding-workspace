# repos/：业务代码仓库

本目录下的每个子目录都是一个**独立的 git 仓库**，目录名就是仓库名（不按前端 / 后端分类），由 `config/repositories.yaml` 登记，hub 仓库通过 `.gitignore` 忽略它们。

```bash
python3 scripts/vibe.py repos sync          # 克隆缺失的仓库，更新已有仓库（只快进，不切分支，不丢改动）
python3 scripts/vibe.py repos status        # 查看各仓库分支、提交、未提交改动、与上游的差距
```

- 在业务仓库里提交、推送：`git -C repos/<仓库名> ...`，或进入该目录操作；提交到的是业务仓库自己的远端。
- 各仓库的技术约定写在它自己的 `AGENTS.md` / `CLAUDE.md`（模板见 `templates/repo/`）。
- 发布时用 `repos lock` 把各仓库提交写入 `repos.lock`，随 hub 提交并打 tag；需要还原某个版本时用 `repos checkout`。
