# 框架分层与升级机制 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 给 hub 增加 `vibe.py framework status / upgrade / adopt / init`，让已落地项目用一条命令把框架层升级到指定版本，且不动项目层、不静默覆盖本地改动。

**Architecture：** 新增独立模块 `scripts/vibe_framework.py`（vibe.py 已近 1000 行，不再往里堆），vibe.py 只负责 CLI 接线。框架源是一个带 `vX.Y.Z` tag 的 git 仓库，缓存为 `.vibe/cache/framework.git`（bare 克隆）；所有「某版本下的文件内容」都用 `git show <tag>:<path>` 读取，三方合并用 `git merge-file`。

**Tech Stack：** Python 3.11+ 标准库、git CLI、unittest。

**Spec：** `docs/superpowers/specs/2026-11-23-framework-upgrade-design.md`

## Global Constraints

- 只依赖 Python 3 标准库 + git；不引入 pip 依赖。
- 升级只动 `framework.yaml` 中 `owned` / `managed_blocks` 声明的路径；`seed` 与项目层（`docs/**`、`tasks/**`、`config/**`、`repos.lock`、`repos/<仓库名>/`、`standards/local/**`）永不改写。
- 受管区块标记：开始行 `<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->`，结束行 `<!-- vibe:end -->`；`.gitignore` 中用 `# vibe:begin …` / `# vibe:end`。识别时只匹配 `vibe:begin` / `vibe:end` 关键字，与注释符号无关。
- 锁定文件 `.vibe/framework.lock`，字段 `source` / `version` / `commit` / `installed`，首行注释「由 vibe.py framework 命令维护，请勿手改」。
- 版本 tag 形如 `v1.1.0`；命令参数与锁定文件中写不带 `v` 的 `1.1.0`。
- `upgrade` 前 hub 工作区必须干净，否则拒绝并不写任何文件；拉取框架源失败时同样不写任何文件。
- 只有 `framework status` 加入 Claude Code 自动允许列表。
- 文档、注释、命令输出用中文；代码标识符用英文。
- Agent 不审批：任何代码都不得改 `status: Approved` / `approvers`。

## Review Focus

1. **从无清单的旧版本升级**（`v1.0.0` 没有 `framework.yaml`，AGENTS.md 也没有区块标记）：期望用目标版本的清单作为基线清单，混合文件在基线无标记时按整文件三方合并——这正是第一次真实升级的路径。→ Task 4 `test_upgrade_from_version_without_manifest`。
2. **本地删掉了区块标记**：期望升级在写任何文件之前停止，并点名文件。→ Task 4 `test_missing_markers_aborts_before_writing`。
3. **框架源不可达 / tag 不存在**：期望给出明确错误、不写任何文件、锁定文件不变。→ Task 2 `test_unknown_version_raises`、Task 4 `test_upgrade_unreachable_source_writes_nothing`。
4. **非 UTF-8 / 二进制框架文件**：期望按字节比较与替换，不因解码崩溃；二进制且两边都改时列为冲突、保留本地。→ Task 4 `test_binary_file_conflict_keeps_local`。
5. **seed 文件与项目层被上游改动**：期望完全不碰（即便上游 `config/project.yaml` 变了）。→ Task 4 `test_seed_and_project_layer_untouched`。

---

### Task 1：清单、路径匹配与受管区块（纯函数，无 git）

**Files:**
- Create: `scripts/vibe_framework.py`
- Test: `tests/test_framework.py`

**Interfaces:**
- Produces:
  - `class FrameworkError(Exception)`
  - `@dataclass Manifest: version: str; owned: list[str]; managed_blocks: list[str]; seed: dict[str, str]`（seed 为「目标路径 → 框架源中的来源路径」，纯路径条目即同名映射）
  - `parse_manifest(text: str) -> Manifest`：只支持顶层标量、`- 列表项`、`  目标: 来源` 三种写法，忽略 `#` 注释
  - `match(pattern: str, path: str) -> bool`：`**` 跨目录，`*` 不跨 `/`，其余按字面
  - `classify(m: Manifest, path: str) -> str`：返回 `"owned" | "managed" | "seed" | "project"`；优先级 managed > seed（按目标路径）> `standards/local/**` 一律为 project > owned > 其余 project
  - `split_block(text: str) -> tuple[str, str, str] | None`：返回（区块前含开始行, 区块内容, 结束行起的剩余部分）；无标记或标记不成对返回 `None`
  - `replace_block(text: str, inner: str) -> str`

- [ ] **Step 1：写失败测试** `tests/test_framework.py`，加载方式照 `tests/test_vibe.py` 第 11–15 行（`importlib` 加载 `scripts/vibe_framework.py`，注册为 `sys.modules["vibe_framework"]`）。

```python
class ManifestTest(unittest.TestCase):
    def test_parse(self):
        m = vf.parse_manifest("version: 1.1.0\nowned:\n  - standards/**   # 注释\n  - .ignore\n"
                              "managed_blocks:\n  - AGENTS.md\nseed:\n  - config/project.yaml\n"
                              "  README.md: templates/project-README.md\n")
        self.assertEqual(m.version, "1.1.0")
        self.assertEqual(m.owned, ["standards/**", ".ignore"])
        self.assertEqual(m.seed, {"config/project.yaml": "config/project.yaml",
                                  "README.md": "templates/project-README.md"})

    def test_match(self):
        self.assertTrue(vf.match("standards/**", "standards/a/b.md"))
        self.assertTrue(vf.match(".claude/skills/**", ".claude/skills/x/SKILL.md"))
        self.assertFalse(vf.match("standards/*", "standards/a/b.md"))
        self.assertFalse(vf.match("standards/**", "standards-x/a.md"))

    def test_classify(self):
        m = vf.Manifest("1", ["standards/**"], ["AGENTS.md"], {"README.md": "templates/project-README.md"})
        self.assertEqual([vf.classify(m, p) for p in ("standards/x.md", "AGENTS.md", "README.md", "docs/prd/a.md",
                                                      "standards/local/x.md")],
                         ["owned", "managed", "seed", "project", "project"])

class BlockTest(unittest.TestCase):
    TEXT = "# 头\n<!-- vibe:begin 说明 -->\n框架\n<!-- vibe:end -->\n## 项目补充规则\n本地\n"
    def test_split_and_replace(self):
        head, inner, tail = vf.split_block(self.TEXT)
        self.assertEqual(inner, "框架\n")
        self.assertTrue(tail.startswith("<!-- vibe:end -->"))
        self.assertEqual(vf.replace_block(self.TEXT, "新\n"),
                         self.TEXT.replace("框架\n", "新\n"))
    def test_hash_comment_markers(self):
        self.assertEqual(vf.split_block("a\n# vibe:begin x\n/repos/*\n# vibe:end\nb\n")[1], "/repos/*\n")
    def test_missing_or_unpaired(self):
        self.assertIsNone(vf.split_block("无标记\n"))
        self.assertIsNone(vf.split_block("<!-- vibe:begin -->\n只有开始\n"))
```

- [ ] **Step 2：运行确认失败** `python3 -m unittest tests.test_framework -v` → 模块不存在报错。
- [ ] **Step 3：实现** Task 1 的全部接口；`match` 用正则翻译（`**` → `.*`，`*` → `[^/]*`，其余 `re.escape`）。
- [ ] **Step 4：运行确认通过** 同上命令 → 全部 OK。
- [ ] **Step 5：提交** `git add scripts/vibe_framework.py tests/test_framework.py && git commit -m "feat(framework): 清单解析、路径归属与受管区块"`

---

### Task 2：框架源缓存与按版本读取

**Files:**
- Modify: `scripts/vibe_framework.py`
- Test: `tests/test_framework.py`

**Interfaces:**
- Consumes: `parse_manifest`, `Manifest`, `FrameworkError`
- Produces:
  - `CACHE_DIR = ".vibe/cache/framework.git"`
  - `class Source`（构造 `Source(root: Path, url: str)`，不立即访问网络）：
    - `fetch() -> None`：缓存不存在则 `git clone --bare --quiet url CACHE_DIR`，存在则 `git fetch --quiet --tags --force origin`；失败抛 `FrameworkError("无法拉取框架源 …")`
    - `versions() -> list[str]`：`v*` tag 去掉 `v`、按语义化版本升序
    - `commit(version) -> str`：tag 对应提交 SHA；tag 不存在抛 `FrameworkError`
    - `files(version) -> list[str]`：`git ls-tree -r --name-only`
    - `read(version, path) -> bytes | None`：不存在返回 `None`
    - `manifest(version) -> Manifest`：该版本有 `framework.yaml` 就用；没有则用**最新**一个带清单的版本的清单（Review Focus 1）；都没有抛错
    - `changelog(after: str, upto: str) -> list[tuple[str, str, list[str]]]`：读 `upto` 版本的 `CHANGELOG.md`，返回 `(版本, 小节名, 条目)`，只含 `after < 版本 <= upto`
  - `semver(v: str) -> tuple[int, int, int]`

CHANGELOG 格式（Task 6 照此写）：`## [1.1.0] - 2026-11-23`，其下 `### 新增` / `### 变更` / `### 修复` / `### 需人工迁移`，条目为 `- ` 开头的行。

- [ ] **Step 1：写失败测试**。新增测试基类 `SourceBase`：在临时目录建一个框架源 git 仓库（`GIT_ENV` 照搬 `tests/test_vibe.py:378`），提供 `release(version, files: dict[str, str|bytes|None])`——写入/删除文件、提交、打 `v{version}` tag。测试：

```python
def test_versions_files_read(self):
    self.release("1.0.0", {"standards/a.md": "A1\n"})                        # 无 framework.yaml
    self.release("1.1.0", {"framework.yaml": MANIFEST, "standards/a.md": "A2\n", "CHANGELOG.md": CHANGELOG})
    s = vf.Source(self.proj, str(self.src)); s.fetch()
    self.assertEqual(s.versions(), ["1.0.0", "1.1.0"])
    self.assertEqual(s.read("1.0.0", "standards/a.md"), b"A1\n")
    self.assertIsNone(s.read("1.0.0", "framework.yaml"))
    self.assertEqual(s.manifest("1.0.0").owned, s.manifest("1.1.0").owned)  # 回退到最新清单
    self.assertTrue((self.proj / ".vibe/cache/framework.git").is_dir())

def test_semver_sort(self):   # 1.10.0 排在 1.9.0 之后
def test_changelog_range(self):  # changelog("1.0.0", "1.2.0") 含 1.1.0、1.2.0，不含 1.0.0；能取到「需人工迁移」条目
def test_unknown_version_raises(self):  # commit("9.9.9") 抛 FrameworkError
def test_fetch_bad_url_raises(self):    # Source(proj, "/不存在").fetch() 抛 FrameworkError，且 .vibe/cache 未留下半成品目录
```

- [ ] **Step 2：运行确认失败**。
- [ ] **Step 3：实现**。git 调用统一走一个 `_git(cwd, *args, binary=False)`；`read` 用 `git show v{ver}:{path}` 取字节。clone 失败时删除残留缓存目录。
- [ ] **Step 4：运行确认通过**。
- [ ] **Step 5：提交** `feat(framework): 框架源缓存与按版本读取`

---

### Task 3：锁定文件、`init`、`adopt`、`status`

**Files:**
- Modify: `scripts/vibe_framework.py`
- Test: `tests/test_framework.py`

**Interfaces:**
- Consumes: Task 1、Task 2 全部
- Produces:
  - `LOCK = ".vibe/framework.lock"`
  - `read_lock(root) -> dict[str, str]`（不存在抛 `FrameworkError("未登记框架版本，请先执行 framework adopt 或 init")`）；`write_lock(root, source, version, commit) -> Path`（`installed` 写当天日期）
  - `local_changes(root, src: Source, version) -> tuple[list[str], list[str]]`：返回（本地改过的 owned 文件, 区块内容被改过的 managed 文件）；owned 文件本地缺失也算改动；managed 文件在基线无标记时按整文件比较
  - `init(root, url, version: str | None) -> list[str]`：目标目录可为空；已存在 `.vibe/framework.lock` 则拒绝；写入目标版本所有 owned 文件、managed 文件（整文件）、seed 文件（按映射取来源，目标已存在则跳过）；写锁定文件；返回写入的路径列表
  - `adopt(root, url, version) -> list[str]`：只写锁定文件，返回 `local_changes` 的两张列表合并结果
  - `status(root) -> str`：输出格式照设计 5.1；拉取失败时「可升级到」一行改为「无法连接框架源：…」，其余照常输出（status 不应因断网失败）

- [ ] **Step 1：写失败测试**：
  - `test_init_writes_layers`：init 后 owned、managed、seed 都在；`README.md` 内容等于源里的 `templates/project-README.md`；源里 `examples/` 未被写入；锁定文件 `version: 1.1.0`、`commit` 等于 tag SHA。
  - `test_init_refuses_when_locked`：第二次 init 抛错。
  - `test_init_keeps_existing_seed`：目标目录已有 `config/project.yaml` 时不覆盖。
  - `test_adopt_lists_local_changes`：手工复制 1.1.0 的文件后改一个 owned 文件、改一个区块内容、改区块外内容 → adopt 返回前两个，不含只改区块外的文件。
  - `test_status_offline`：锁定文件里的 source 改成不存在的路径且删掉缓存后，`status` 仍返回包含「框架版本：1.1.0」与「无法连接框架源」的文本。
- [ ] **Step 2：运行确认失败**。
- [ ] **Step 3：实现**。锁定文件用简单 `key: value` 行读写，不复用 YAML 解析。
- [ ] **Step 4：运行确认通过**。
- [ ] **Step 5：提交** `feat(framework): init / adopt / status 与锁定文件`

---

### Task 4：`upgrade`（三方合并与报告）

**Files:**
- Modify: `scripts/vibe_framework.py`
- Test: `tests/test_framework.py`

**Interfaces:**
- Consumes: Task 1–3 全部
- Produces:
  - `@dataclass Change: path: str; action: str; note: str = ""`，`action` 取值：`"替换" | "保留本地" | "合并" | "冲突" | "新增" | "删除" | "保留并警告"`
  - `plan_upgrade(root, src: Source, base: str, target: str) -> list[Change]`：只计算不写文件
  - `merge3(local: bytes, base: bytes, upstream: bytes, labels: tuple[str, str, str]) -> tuple[bytes, bool]`：`git merge-file -p -L 本地 -L v{base} -L v{target}`，返回（结果, 是否有冲突）；任一侧不能按 UTF-8 解码 → 直接返回（local, True）
  - `upgrade(root, to: str | None = None, dry_run=False, verify=True) -> str`：返回报告文本；`to` 缺省为最新版本；`verify=False` 跳过自测与 lint（测试用）

决策规则（逐个出现在「基线清单 ∪ 目标清单」中的 owned / managed 路径，基线清单取 `src.manifest(base)`）：

| 条件 | action |
|---|---|
| 本地 = 基线 且 上游存在 | 替换（上游 = 基线时不记入报告） |
| 本地 ≠ 基线，上游 = 基线 | 保留本地 |
| 本地 ≠ 基线，上游 ≠ 基线 | `merge3` → 合并 / 冲突（冲突时写入带标记的结果） |
| 基线无、上游有 | 新增（本地已有同名文件且内容不同 → 按基线为空做 `merge3`） |
| 上游无，本地 = 基线 | 删除 |
| 上游无，本地 ≠ 基线 | 保留并警告 |
| managed 文件 | 对 `split_block` 得到的区块内容套用上表；基线无标记 → 按整文件套用上表（Review Focus 1）；基线有标记而本地无 → 在写任何文件前抛 `FrameworkError`，点名文件（Review Focus 2） |

`upgrade` 流程：读锁定文件 → `git status --porcelain` 非空则拒绝 → `src.fetch()` → 目标不高于当前版本则报「已是最新」→ `plan_upgrade` → `dry_run` 时只返回报告 → 写文件 → 若 `scripts/codex_sync.py` 存在则运行它 → `verify` 时运行 `python3 -m unittest discover tests` 与 `python3 scripts/vibe.py lint`，失败不回滚，只在报告中标红 → 写锁定文件 → 报告。

报告依次包含：版本跨度、各 action 的文件清单、`src.changelog(base, target)` 中的「需人工迁移」条目（单独一节，跨多个版本时逐版列出）、其余变更说明、建议分支名 `chore/vibe-upgrade-{target}`、下一步（评审后提交并发 PR）。

- [ ] **Step 1：写失败测试**（共用 Task 2 的 `SourceBase`，项目先用 1.1.0 `init`，源再发 1.2.0）：
  - `test_unchanged_file_replaced`、`test_local_change_kept_when_upstream_same`
  - `test_both_changed_merges_cleanly`：本地改第 1 行、上游改第 5 行 → 两处都在，action 合并
  - `test_both_changed_conflict`：同一行 → 文件含 `<<<<<<<`，action 冲突，报告列出该文件
  - `test_added_and_deleted`：上游新增文件被写入；上游删除、本地没改的文件被删除；上游删除、本地改过的保留并在报告中警告
  - `test_managed_block_only_inner_replaced`：区块外的「项目补充规则」原样保留，区块内更新
  - `test_missing_markers_aborts_before_writing`：删掉本地 AGENTS.md 标记 → 抛错，且其他 owned 文件仍是 1.1.0 内容
  - `test_upgrade_from_version_without_manifest`：源 1.0.0 无清单、AGENTS.md 无标记；项目 `adopt 1.0.0` 后（未改 AGENTS.md）升级到 1.1.0 → AGENTS.md 等于 1.1.0 带标记版本；改过 AGENTS.md 时 → 走整文件合并
  - `test_binary_file_conflict_keeps_local`：owned 下的 `.png` 两边都改 → 本地字节不变、action 冲突
  - `test_seed_and_project_layer_untouched`：上游改 `config/project.yaml`、`README.md` 来源 → 项目文件不变；`docs/prd/x.md` 不变
  - `test_dirty_tree_refused`：项目有未提交改动 → 抛错，文件不变
  - `test_dry_run_writes_nothing`：报告非空，所有文件与锁定文件不变
  - `test_changelog_migration_section`：1.1.0→1.3.0 报告中「需人工迁移」节含 1.2.0 与 1.3.0 的条目
  - `test_upgrade_unreachable_source_writes_nothing`：source 改为不存在的路径且无缓存 → 抛错，锁定文件不变
  - `test_lock_updated`：升级后锁定文件 `version: 1.2.0`
- [ ] **Step 2：运行确认失败**。
- [ ] **Step 3：实现**。先完整算出 `plan_upgrade` 并做所有「会中止」的检查，再统一写文件。冲突文件只写冲突标记，不另存 `.orig`（交给实现者的决定：git 本身可还原）。
- [ ] **Step 4：运行确认通过**，并跑全部测试 `python3 -m unittest discover tests -v`。
- [ ] **Step 5：提交** `feat(framework): upgrade 三方合并与升级报告`

---

### Task 5：CLI 接线与权限

**Files:**
- Modify: `scripts/vibe.py`（模块说明第 3–17 行、`main()` 第 888 行起）
- Modify: `.claude/settings.json`
- Test: `tests/test_vibe.py`（`CliTest`）

**Interfaces:**
- Consumes: `vibe_framework.init / adopt / status / upgrade / FrameworkError`
- Produces: CLI `vibe.py framework {status,upgrade,adopt,init} [--to X] [--dry-run] [--version X] [--source URL]`

- [ ] **Step 1：写失败测试**：`CliTest` 中 `main(["--root", tmp, "framework", "status"])` 在无锁定文件时返回 1 且 stderr 含「framework adopt」；`main(["--root", 空目录, "framework", "init", "--source", 源])` 返回 0（init 不要求 `config/project.yaml` 已存在）。
- [ ] **Step 2：运行确认失败**。
- [ ] **Step 3：实现**。vibe.py 用 `sys.path.insert(0, 脚本目录)` 后 `import vibe_framework`；`framework init` 分支绕过 `find_root`，直接用 `--root` 或当前目录；`FrameworkError` 与 `VibeError` 一样打印「错误：…」返回 1。`adopt` 无锁定文件时 `--source` 必填。settings.json 的 allow 加 `"Bash(python3 scripts/vibe.py framework status*)"`。
- [ ] **Step 4：运行确认通过**，全部测试通过。
- [ ] **Step 5：提交** `feat(framework): vibe.py framework 命令接线`

---

### Task 6：框架源内容改造（清单、CHANGELOG、区块标记、README 拆分）

**Files:**
- Create: `framework.yaml`、`CHANGELOG.md`、`standards/README.md`、`templates/project-README.md`、`standards/local/README.md`
- Modify: `AGENTS.md`、`CLAUDE.md`、`.gitignore`、`README.md`、`standards/33-Git协作规范.md`（新增「框架升级」小节）、`adapters/README.md`（一句话指向 `framework` 命令）
- Test: `tests/test_framework.py`（`RepoManifestTest`）

内容决定：
- `framework.yaml` 照设计第 3 节，`version: 1.1.0`；seed 增加 `README.md: templates/project-README.md` 与 `standards/local/README.md`（`standards/local/**` 虽落在 `standards/**` 下，按 Task 1 的 `classify` 归项目层）。
- `AGENTS.md`：第 1 行标题后到第 8 节结束全部放进区块；区块后加 `## 9. 项目补充规则`，内容为「项目特有规范见 `standards/local/`，与通用规范冲突时以项目补充为准。」
- `CLAUDE.md`：`@AGENTS.md` 之后的全部内容放进区块；区块后加 `## 项目补充`（空占位说明）。
- `.gitignore`：现有内容放进 `# vibe:begin` 区块，并加入 `/.vibe/cache/`。
- `README.md` → `standards/README.md`：`standards/README.md` 现有的「规范索引」保留在最前；其后追加根 README 的核心理念、目录、生命周期、引入到新项目、人类常用命令各节。「引入到新项目」改写为 `framework init` / 复制后 `adopt` 两种方式，并新增「升级框架」小节。根 `README.md` 改为框架源仓库自己的简短首页，链接 `standards/README.md`。
- `templates/project-README.md`：项目首页骨架（项目名、业务仓库清单位置、常用命令、框架版本查看方式 `vibe.py framework status`）。
- `CHANGELOG.md`：`## [1.1.0] - 2026-11-23`，「新增」写 framework 命令与 `standards/local/`；「变更」写 repos 按仓库名组织；「需人工迁移」写：① `config/repositories.yaml` 键改为仓库名并删除 `name` / `local_path` 字段，把 `repos/backend` 等目录改名；② TASK 的 `repo` 字段改为仓库名；③ 复制方式落地的项目先 `framework adopt --version 1.0.0`。`## [1.0.0] - 2026-11-17` 写「首个版本」。

- [ ] **Step 1：写失败测试** `RepoManifestTest`（直接读本仓库）：`framework.yaml` 能解析；每个 owned / managed / seed 来源模式至少匹配到一个已跟踪文件（`git ls-files`）；`examples/`、`docs/superpowers/`、`media/`、`tasks/` 下的文件以及根目录的 `ZB *.md` 草稿都归类为 `project`（即不分发）；`AGENTS.md`、`CLAUDE.md`、`.gitignore` 的 `split_block` 不为 `None`。
- [ ] **Step 2：运行确认失败**。
- [ ] **Step 3：完成上述内容改动**，然后 `python3 scripts/codex_sync.py`（AGENTS.md 不参与生成，但确认无漂移）。
- [ ] **Step 4：验证**：`python3 -m unittest discover tests -v` 全通过；`python3 scripts/vibe.py lint` 通过；`python3 scripts/codex_sync.py --check` OK；`cd examples/channel-recommendation && python3 ../../scripts/vibe.py lint` 通过。
- [ ] **Step 5：提交** `feat(framework): 框架清单、CHANGELOG、受管区块与 README 拆分`

---

### Task 7：端到端演练（scratchpad，不进仓库）

- [ ] **Step 1**：在 scratchpad 用本仓库建一个临时框架源：`git clone` 本仓库到 `src/`，在 `41fd98d` 打 `v1.0.0`，在本分支最新提交打 `v1.1.0`（只在临时副本里打 tag）。
- [ ] **Step 2**：模拟已落地项目：把 `v1.0.0` 的内容导出到 `proj/`、`git init` 并提交，改一个 owned 文件（如 `standards/31-编码规范.md` 末尾加一行）、在 AGENTS.md 末尾追加项目规则。
- [ ] **Step 3**：执行 `framework adopt --version 1.0.0 --source ../src` → 输出列出上述两个文件。
- [ ] **Step 4**：执行 `framework upgrade --to 1.1.0 --dry-run` 再执行正式升级 → 预期：本地改动被合并保留；AGENTS.md 带上区块标记；报告列出 CHANGELOG 中的「需人工迁移」三条；自测与 lint 结果写在报告里；`config/`、`docs/` 无改动（`git status` 核对）。
- [ ] **Step 5**：把演练命令与结果摘要记入本计划末尾「演练记录」，随下一次提交。

---

### Task 8：发布（需人类确认后执行）

前置：本分支上另一个会话未提交的 PRD 相关改动和 `ZB Web English Version (ZBEN) PRD.md` 需先由人决定去留；它们不属于本计划。

- [ ] **Step 1**：人确认后，建 `main` 分支（当前远端没有 `main`，默认分支是 `feature/claude`），合入本分支。
- [ ] **Step 2**：打 tag `v1.0.0` → `41fd98d`，`v1.1.0` → 合并后的 `main` 提交。
- [ ] **Step 3**：经人确认后推送 `main` 与两个 tag，并把远端默认分支改为 `main`（GitHub 设置，由人操作）。
- [ ] **Step 4**：在已落地项目上执行 `framework adopt --version 1.0.0`、`framework upgrade --to 1.1.0`，产出 PR 交人评审——这是第一次真实验证。

---

## 演练记录（2026-11-23）

在 `<scratch>/drill/` 下用临时副本演练首次真实升级路径（未在本仓库创建任何 tag / 提交）。

### 命令

```bash
git clone -b feature/framework-upgrade <本仓库> <scratch>/drill/src
git -C src tag v1.0.0 41fd98d && git -C src tag v1.1.0 HEAD        # 仅临时副本
git -C src archive v1.0.0 | tar -x -C proj                         # v1.0.0 无 framework.yaml、无区块标记
# proj：git init + 提交；standards/31-编码规范.md 末尾加一行；AGENTS.md 末尾追加「项目本地规则」；提交
cp src/scripts/vibe.py src/scripts/vibe_framework.py proj/scripts/  # 引导：旧脚本没有 framework 命令；提交
python3 scripts/vibe.py framework adopt --version 1.0.0 --source ../src
python3 scripts/vibe.py framework status
python3 scripts/vibe.py framework upgrade --to 1.1.0 --dry-run
python3 scripts/vibe.py framework upgrade --to 1.1.0
```

### 关键输出

- adopt：`已登记框架版本 1.0.0；与该版本不同的框架文件 3 个`：`scripts/vibe.py`（引导副本）、`standards/31-编码规范.md`、`AGENTS.md`。
- dry-run 与正式升级报告一致：冲突 1（`AGENTS.md`）、合并 1（`scripts/vibe.py`）、新增 2、替换 31、保留本地 1（`standards/31-编码规范.md`）；「需人工迁移」列出 CHANGELOG 三条；自测与 lint：`codex_sync` 通过、`unittest` 通过、`lint` 失败（`config/repositories.yaml` 键与仓库名不一致，3 条，即待人工迁移项），报告注明「升级结果未回滚，请修复后再提交」。

### 检查

- ✅ 本地改动保留：`31-编码规范.md` 末行保留；`scripts/vibe.py` 自动合并。
- ✅ `AGENTS.md` / `CLAUDE.md` / `.gitignore` 带上 `vibe:begin/end` 区块标记，本地追加的「项目本地规则」保留。
- ⚠️ `AGENTS.md` 末尾本地追加与上游新增的「## 9. 项目补充规则」位于同一处，产生冲突标记，需人工保留两者（见下方发现）。
- ✅ 报告列出「需人工迁移」三条；自测与 lint 结果写入报告。
- ✅ `git status` 无 `config/`、`docs/` 改动；项目 `README.md` 未被触碰。
- 发现：v1.0.0 的 `.gitignore` 未忽略 `.vibe/cache/`，adopt 后 `git add -A` 会把框架缓存仓库提交进项目（升级后 `.gitignore` 才带上忽略规则）。已在 `standards/README.md` 的 adopt 说明中提示先排除。
