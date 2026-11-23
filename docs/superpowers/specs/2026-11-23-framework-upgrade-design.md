# 框架分层与升级机制设计

> 状态：已确认（2026-11-23，按默认选项定稿） ｜ 日期：2026-11-23 ｜ 关联讨论：骨架 vs 插件（结论：骨架为主 + 可升级的框架层）

## 1. 背景与目标

现在落地方式是「复制模板仓库 → 填配置」。复制之后，项目里的框架文件（规范、模板、Agent、Skill、脚本）就和框架源分叉了：框架后续的修复与改进（例如 repos/ 改为按仓库名组织）只能靠人工逐个项目合并，项目越多成本越高，也越容易漏。

**目标**

1. 已落地项目执行一条命令即可把框架升级到指定版本，产出一个可评审的变更（PR）。
2. 升级**只动框架层**，项目层（文档、任务、配置、锁定文件）一律不碰。
3. 项目改过的框架文件不被静默覆盖：能自动合并的自动合并，合并不了的明确列出冲突。
4. 任何时刻都能回答：「这个项目用的是框架哪个版本、本地改了哪些框架文件」。
5. 仍然只依赖 Python 3 标准库 + git，Claude Code 与 Codex 同样适用。

**非目标**

- 不做插件化（插件仅作为日后 Claude Code 执行层的可选分发渠道）。
- 不自动推送升级到各项目（升级由项目方主动发起）。
- 不自动迁移项目层数据（如配置格式变化）：由版本说明给出迁移步骤，`vibe.py lint` 尽量检测未迁移的情况。

## 2. 方案对比

| 方案 | 做法 | 优点 | 缺点 |
|---|---|---|---|
| A. 物理搬家 | 框架文件统一挪到 `.vibe/` 目录，升级整目录替换 | 边界一目了然 | `.claude/`、`.codex/`、`.agents/` 的位置由工具规定，挪不走；所有 Agent / Skill / 规范中的 `standards/xx.md` 路径都要改，人也要适应新路径 |
| **B. 原地 + 归属清单 + 三方合并（推荐）** | 文件位置不变；框架源中的清单声明哪些路径归框架；项目记录安装时的版本；升级时用「旧版本 / 新版本 / 本地」三方合并 | 不改任何路径；改过的文件可自动合并；纯标准库 + git | 需要自己实现清单与合并逻辑（约 300 行） |
| C. 直接用 copier / cruft | 把框架仓库改造成 copier 模板 | 现成的三方升级能力 | 引入 pip 依赖；要改造成 Jinja 模板；对「混合文件」（AGENTS.md）的受管区块支持弱 |
| D. git subtree / submodule | 框架作为子树或子模块 | git 原生 | submodule 只能放在一个子目录，无法落到 `.claude/` 等固定位置；subtree 合并历史混乱，非 git 专家难以操作 |

**选择 B。** A 的路径改动代价大，C 的依赖与模板改造不划算，D 不满足固定目录的约束。

## 3. 文件归属

框架源仓库根目录新增 `framework.yaml`，声明三类路径：

```yaml
# framework.yaml（框架源仓库维护，随版本发布）
version: 1.1.0
owned:            # 框架拥有：升级时覆盖 / 合并
  - standards/**
  - templates/**
  - scripts/**
  - tests/**
  - adapters/**
  - .claude/agents/**
  - .claude/skills/**
  - .claude/hooks/**
  - .claude/settings.json
  - .codex/**
  - .agents/**
  - .github/workflows/docs-lint.yml
  - .github/PULL_REQUEST_TEMPLATE.md
  - repos/README.md
  - .ignore
managed_blocks:   # 混合文件：只替换受管区块，区块外由项目维护
  - AGENTS.md
  - CLAUDE.md
  - .gitignore
seed:             # 仅初始化时生成一次，之后归项目所有、升级不碰
  - config/project.yaml
  - config/repositories.yaml
  - docs/project/overview.md
  - .github/CODEOWNERS
  - README.md
# 不分发（只存在于框架源仓库）：examples/、media/、docs/superpowers/、草稿文件
```

项目层（永不被升级触碰）：`docs/**`（除 seed）、`tasks/**`、`config/**`、`repos.lock`、`repos/<仓库名>/`、`standards/local/**`。

### 3.1 混合文件：受管区块

`AGENTS.md`、`CLAUDE.md`、`.gitignore` 中，框架内容放在受管区块里：

```markdown
<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->
……十条规则、生命周期、角色边界……
<!-- vibe:end -->

## 项目补充规则
（项目自己的约定写在区块外，升级不受影响）
```

- 升级时只替换 `vibe:begin` 与 `vibe:end` 之间的内容；区块外原样保留。
- 区块内被本地改过：按普通文件走三方合并（见第 5 节）。
- 这样宪法仍然是常驻加载的（Codex 读 AGENTS.md、Claude Code 经 CLAUDE.md 引用），项目补充也在同一文件里，Agent 不会漏看。

### 3.2 项目定制规范：覆盖层

- 项目特有的规范写在 `standards/local/`（项目层），在 AGENTS.md 区块外登记：「项目补充规范见 `standards/local/`，与通用规范冲突时以项目补充为准」。
- **不建议直接改框架文件**；改了也能工作，只是每次升级都要合并。`vibe.py framework status` 会列出这些文件，提醒把改动沉淀到 `standards/local/`，或作为改进提回框架源。

### 3.3 框架说明文档

框架源的 `README.md` 是「框架介绍」，项目里的 `README.md` 应是「项目介绍」。因此：框架使用说明移到 `standards/README.md`（框架拥有，随升级更新）；项目 `README.md` 只在初始化时从模板生成一次。

## 4. 版本记录

项目根目录新增 `.vibe/framework.lock`（项目层，随项目提交）：

```yaml
# 由 vibe.py framework 命令维护，请勿手改
source: git@github.com:your-org/vibecoding-framework.git
version: 1.1.0
commit: 3f2a9c1e...（框架源对应提交）
installed: 2026-11-23
```

- `source` 是框架源仓库；`version` 对应其 git tag（`v1.1.0`）。
- 判断「本地是否改过某个框架文件」时，取框架源在该 tag 下的同一文件作为基线比较，因此不需要在锁定文件里记录每个文件的哈希。
- 框架源缓存到 `.vibe/cache/`（加入 `.gitignore`），避免每次重新克隆。

## 5. 命令设计

全部为 `vibe.py framework` 子命令，只用标准库 + git。

### 5.1 `framework status`

```
框架版本：1.1.0（源：your-org/vibecoding-framework）
可升级到：1.2.0、1.3.0
本地改过的框架文件（升级时需要合并）：
  - standards/31-编码规范.md
  - .claude/skills/implement/SKILL.md
受管区块被改过：无
```

### 5.2 `framework upgrade [--to 1.3.0] [--dry-run]`

前置检查：hub 工作区必须干净（否则拒绝，避免和未提交改动混在一起）；建议先建分支 `chore/vibe-upgrade-1.3.0`。

逐个文件按下表处理（基线 = 旧版本内容，上游 = 新版本内容，本地 = 项目当前内容）：

| 情况 | 处理 |
|---|---|
| 本地 = 基线（没改过） | 直接替换为上游 |
| 本地改过，上游没变 | 保留本地 |
| 本地改过，上游也变了 | `git merge-file` 三方合并；成功则写入，冲突则写入冲突标记并列入报告 |
| 上游新增 | 新建 |
| 上游删除，本地没改过 | 删除 |
| 上游删除，本地改过 | 保留并警告 |
| 受管区块文件 | 只对区块内容执行上述规则 |
| seed 与项目层文件 | 不动 |

升级完成后自动执行：

1. 若 `.claude/agents` 或 `.claude/skills` 有本地改动被合并 → 运行 `codex_sync.py` 重新生成 Codex 执行层；
2. 运行框架自测与 `vibe.py lint`；
3. 更新 `.vibe/framework.lock`；
4. 输出报告：新版本的变更说明（CHANGELOG 中两个版本之间的条目），**其中「需人工迁移」的条目单独列出**（如配置格式变化），以及冲突文件清单。

`--dry-run` 只输出将要发生的变更，不写文件。

### 5.3 `framework adopt --version 1.1.0`

给**已经用旧方式复制落地**的项目补登记：写入 `framework.lock`，并按该版本比对，列出本地与之不同的框架文件（视为本地改动）。之后即可正常 `upgrade`。版本选择原则：选落地时复制的那个版本；不确定时选最接近的版本，差异会作为本地改动在升级时合并。

### 5.4 `framework init --source <url> [--version 1.1.0]`

新项目初始化（替代「复制仓库再删 examples」）：在空目录或已有 hub 目录中，按清单写入框架文件、受管区块与 seed 文件，生成 `framework.lock`。旧的「复制模板仓库」方式仍然可用，复制后执行一次 `adopt` 即可。

### 5.5 权限

- `framework status` 加入 Claude Code 的自动允许列表；
- `upgrade` / `adopt` / `init` 会改动大量文件，不自动允许，执行时需人确认；升级结果以 PR 形式由人评审合入。

## 6. 框架源仓库的发布规则

1. 主干 `main` + 语义化版本 tag（`v1.2.0`）。
   - **补丁版本**：修正错别字、修 bug，不改变流程；
   - **次版本**：新增规范 / Skill / 命令，向下兼容；
   - **主版本**：流程或配置格式不兼容的变化，CHANGELOG 必须写明迁移步骤。
2. 根目录 `CHANGELOG.md`，每个版本分「新增 / 变更 / 修复 / 需人工迁移」四节，`upgrade` 报告直接引用。
3. 发布前在示例项目上演练一次 `upgrade`（框架自测中覆盖）。
4. 能被机器检测的迁移项，尽量做成 `vibe.py lint` 规则（例如这次「清单键必须与仓库名一致」），让未迁移的项目在 CI 中自动暴露。

## 7. 对现有内容的改动

| 改动 | 说明 |
|---|---|
| 新增 `framework.yaml`、`CHANGELOG.md` | 框架源仓库根目录 |
| `AGENTS.md`、`CLAUDE.md`、`.gitignore` | 加受管区块标记，区块外留出「项目补充」位置 |
| `README.md` → `standards/README.md` | 框架使用说明迁移；新增 `templates/project-README.md` 作为 seed |
| `scripts/vibe.py` | 新增 `framework status / upgrade / adopt / init` |
| `tests/` | 用本地临时 git 仓库模拟框架源的多个 tag，覆盖第 5.2 节表格中的每种情况、受管区块、冲突报告、dry-run |
| `.claude/settings.json` | 允许 `framework status` |
| 新增 `standards/local/README.md` | 说明覆盖层用法（项目层，作为 seed） |

## 8. 前置条件

框架源需要先有可引用的版本：当前代码在 `feature/claude`、`feature/codex` 分支上，需要合入 `main` 并打第一个 tag（建议 `v1.0.0` = 当前已提交内容，`v1.1.0` = 本次 repos 按仓库名组织 + 升级机制）。已落地的项目随后执行 `framework adopt --version 1.0.0`，再 `upgrade --to 1.1.0`，这正好是对本机制的第一次真实验证。

## 9. 风险与应对

| 风险 | 应对 |
|---|---|
| 三方合并结果语义不对（文本能合并，但规则自相矛盾） | 升级产出 PR 由人评审；报告中突出「本地改过且被合并」的文件 |
| 项目大量直接改框架文件，升级冲突多 | `framework status` 持续提示；引导改动沉淀到 `standards/local/` 或回馈框架源 |
| 框架源为私有仓库，拉取需要权限 | 使用执行者本人的 git 凭证；拉取失败时给出明确提示，不做任何写入 |
| 受管区块标记被误删 | 升级时检测不到区块 → 停止并报告，不猜测位置 |
| 升级跨多个主版本 | 报告列出途经各版本的「需人工迁移」条目；建议逐个主版本升级 |

## 10. 已确认的决定（2026-11-23）

1. **框架源仓库**：沿用当前仓库 `cmg-vibecoding-workspace`，合入 `main` 后打 tag；不另建框架仓库。
2. **首个版本号**：`v1.0.0` 指向已推送的 `41fd98d`；本次改动（repos 按仓库名组织 + 升级机制）发布为 `v1.1.0`。
3. **README 迁移**：框架使用说明移到 `standards/README.md`；项目 `README.md` 由 `templates/project-README.md` 在初始化时生成一次。

## 11. 交给实现者自行决定的部分

- 路径匹配的具体实现（`fnmatch` / `pathlib.match`）、缓存目录的更新策略；
- 报告的具体排版；
- 冲突文件除写入冲突标记外，是否同时保留 `.orig` 备份。
