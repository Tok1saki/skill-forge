# 变更记录

本文件记录用户可见的改动。格式参考 Keep a Changelog，版本号使用语义化版本。

## [2.2.0] - 2026-12-31

### 新增

- 发布流程改为双轨：默认**单人轨**适合单人维护、低风险或无外部评审要求的改动，本地校验与测试通过并获得授权后直接提交、推送 `main`；**复杂发布轨**保留给公开首发、多人协作/外部贡献、破坏性/高风险改动和需要独立评审的发布，仍走功能分支 → PR → CI → 评审 → 合并。
- `gh` 明确为复杂发布轨的可选加速器，不是单人轨的前置依赖；复杂轨缺少 `gh` 时按短时间盒处理，优先给出已推送分支与 compare 链接，不默认使用浏览器自动化。

### 变更

- 更新 `SKILL.md`、`README.md`、`docs/CONTRIBUTING.md` 与 `references/evolution-and-collaboration.md` 的发布规则：单人轨不跳过本地验证，CI 是推送后审计信号，失败需修复或回退；复杂轨合并前仍需 CI 全绿与评审。
- 更新脚手架模板的 README、CONTRIBUTING、PLATFORMS 与 PR 模板：生成的 skill 默认继承单人轨，同时保留复杂发布轨；PR 模板标注为复杂轨/外部贡献使用。
- 记录 2026-12-31 复盘：一次本地已完成的小更新走分支 + PR，从提交到合并约 25 分钟；CI 很快，主要耗时在缺少 `gh`、HTTP 408 与浏览器自动化。因此默认单人轨并保留复杂轨；`gh` 的安装与登录留待后续确有公开发布需求时再配置。
- 新增 2 项回归测试：根仓库文档必须同时说明单人轨与复杂发布轨；脚手架生成的 README 与 CONTRIBUTING 也必须包含两条轨道（测试总数 17 → 19）。

### 验证

- Linux 本地：`python3 scripts/validate_skill.py --root . --standard-repo --portable` 通过；`python3 -m unittest discover -s tests -v` 19 项全部通过。

## [2.1.0] - 2026-12-28

### 变更

- `skill-forge` 自身改为按任务目标自动触发（`disable-model-invocation: false`）：仅在创建、审查、改进、打包或发布 skill 的任务中启用；普通问答、写代码、排查问题与普通项目交付不触发；仍支持 `/skill-forge` 显式调用与退出指令。
- README、贡献指南、平台说明、PR 模板与 CI 中针对本仓库的校验命令移除 `--explicit-only`；校验器对显式调用型目标仍保留该要求。
- 安装器按目标 `SKILL.md` 的调用方式决定是否追加 `--explicit-only`，避免把自动触发型仓库误判为不通过。

## [2.0.0] - 2026-12-28

### 新增

- 标准仓库默认交付：`requirements.txt`、`docs/PLATFORMS.md`、PR 模板、`tests/`、跨平台安装器与双平台 CI；原型轻量路径需显式标注。
- 跨平台可移植性校验层 `--portable`，检查 Linux/Windows 声明、安装器与测试、依赖版本固定、CI 矩阵、个人绝对路径、敏感信息与平台不可用路径。
- Python 跨平台安装器 `scripts/install.py`，含暂存目录校验、带时间戳备份、重装幂等、可选 `--install-deps`；`install.sh` / `validate.sh` 降为可选 Bash 包装。
- 模板更新：`install.py`、`PLATFORMS.md`、`PULL_REQUEST_TEMPLATE.md`、`requirements.txt`、生成后的单元测试、双平台矩阵工作流、Linux/Windows 通用 README 与贡献指南。
- 脚手架生成后自动初始化本地 Git `main` 分支（不自动提交、不推送），并校验 GitHub Actions 表达式不会被模板渲染误判为占位符。
- 校验器新增失败案例测试；根仓库测试改为纯 Python，不依赖 Bash 或固定 `/tmp`，覆盖 Linux/Windows 路径、反向校验、脚手架端到端和安装/重装/备份。
- 校验器支持 `skills/*/SKILL.md` 多技能技能包仓库布局：逐技能检查结构、名称与目录一致性，根级标准仓库/可移植性检查只执行一次；新增 bundle 通过与嵌套技能名不匹配两个回归测试（当前共 17 项通过）。

### 变更

- `scripts/validate_skill.py` 在 shell 不可用时跳过 shell 语法检查并明确提示；对个人绝对路径给出更清晰错误。
- 项目测试与 README 改为 Python 直接调用；Windows 原生依赖的验证状态单独记录。

### 修复

- `scripts/validate_skill.py` 在 Windows 非 UTF-8 控制台输出中文时使用可替换字符，避免 `UnicodeEncodeError` 让校验器自身崩溃；CI 工作流设置 `PYTHONUTF8=1`。

### 验证

- 2026-12-28 GitHub Actions `validate`（run 52215825777，commit `f954506`）在 `ubuntu-latest` / `windows-latest` × Python 3.10 / 3.12 的 4 个矩阵任务全部通过。

### 安全与隐私

- 技能目录不包含个人画像、制作日志、密钥、cookies 或内部日志。
- 安装器不修改个人数据目录 `~/.dsh/skill-forge/`。

## [1.0.0] - 2026-12-25

### 新增

- 通用技能制作 skill `skill-forge`，仅在用户明确调用 `/skill-forge` 时启用。
- 三种工作模式：新建、审查改进、发布打包。
- 从需求澄清、Skill Spec、结构选择到骨架生成、内容编写、验证和交付的完整工作流。
- 标准仓库骨架生成脚本 `scripts/scaffold_skill.py`，默认生成显式调用型 skill。
- 通用校验脚本 `scripts/validate_skill.py` 与 `scripts/validate.sh`，检查 frontmatter、名称、显式调用、占位符残留、脚本语法和标准仓库文件。
- 统一安装脚本 `scripts/install.sh`，支持自定义技能根目录和旧版本备份。
- 方法参考文档：skill 结构、需求澄清、验证测试、演进协作。
- 真实演进案例 `cases/teach-me.md`（从部署排错案例到教学 skill）。
- GitHub Actions 校验工作流、贡献指南和单元测试。

### 安全与隐私

- 技能目录不包含个人画像、制作日志、密钥、cookies 或内部日志。
- 安装脚本不会修改个人数据目录 `~/.dsh/skill-forge/`。
