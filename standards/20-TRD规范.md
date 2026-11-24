# TRD 规范

`refs` 关联一份已批准的 PRD。`repos` 填写 `config/repositories.yaml` 中的目标仓库键。改动控制面自身或单仓模式的 `apps/` 时使用 `hub`。

## 文档内容

- **现状分析**。写清已有实现，引用实际的代码路径与入口。
- **影响范围**。按仓库写清改动边界和依赖。
- **详细设计**。每项用三级标题，例如 `### TD-001-01 查询接口`。写明关联的 FR 和实施步骤。跨仓库时写清分工与先后顺序。按改动需要写接口契约、数据迁移、兼容性、安全和关键决策。
- **验证要点**。列出开发需要验证的行为和可运行的命令。涉及数据迁移或兼容性变更时，写清相应检查和恢复方式。

遇到影响实现的未决问题，向对应负责人确认。PRD 规则存在冲突时，回到 PRD 处理。

## 工程初始化

同一 TRD 可同时登记迭代仓库和新建空仓。`repos` 列出全部目标，`init_repos` 只列新建仓库，写成 `[demo-web@<40 位模板提交>, demo-server@<40 位模板提交>]`。这里只接受已登记的独立 Git 仓库。`init_repos` 缺省或为空时，沿用迭代流程。

- 新建项在 TRD 正文记录工程名、技术栈版本、模板来源与提交、默认分支、安装和构建命令，并把仓库配置填入 `config/repositories.yaml`。迭代项引用现有代码与仓库规则。
- 新建项须配置目标 `url`、模板 `template_url`、`stack` 和 `build_command`。`project_name` 缺省为仓库键，`default_branch` 缺省为 `main`。需要预装依赖时配置 `install_command`。命令按参数执行，可用 `pnpm install --frozen-lockfile`、`pnpm build` 或 `mvn -B package`。复合操作放入已评审的模板脚本。
- 模板发布到独立 Git 仓库，由 TRD 固定到完整提交号。模板文件名与 UTF-8 正文可使用 `__PROJECT_NAME__`。Java 模板可用 `__JAVA_PACKAGE__` 表示包名、`__JAVA_PACKAGE_PATH__` 表示包目录，并在业务仓库配置填写 `java_package`。把依赖锁文件、构建入口及仓库的 `AGENTS.md` 随模板提交。实际环境凭证通过本地配置或环境变量注入。
- TRD 获批后运行 `$init-project <TRD-ID>`。它检查远程是否为空，在临时目录验证构建，再生成首次本地提交。业务任务由 `$implement` 实施。迭代仓库沿用 `$repo-sync` 和 `$implement`。

## 检查清单

- [ ] 目标仓库、代码路径和实施步骤明确。
- [ ] 每条需求都能找到对应的设计项。
- [ ] 影响接口、数据或安全时，约定足够支撑开发与验证。
- [ ] `vibe.py gate <TRD-ID>` 通过，可以提交技术负责人审批。
