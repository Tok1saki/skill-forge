# skill-forge

面向 DeepSeek Harness（DSH）与通用 `SKILL.md` 生态的**技能制作技能**（meta-skill）。它把“我想做一个能处理某类问题的 skill”推进成一份边界清晰、可安装、可校验、可维护、可协作、可跨平台开发的技能仓库。

当用户的任务目标明确是创建、审查、改进、打包或发布一个 Agent Skill 时，它会自动启动；普通问答、写代码、排查问题或普通项目交付不会触发，也不会替目标 skill 执行领域任务。仍可用 `/skill-forge` 显式调用。

## 设计目标

- **触发边界清晰**：当前任务目标就是制作/审查/改进/打包/发布 skill 时自动启用；普通任务不因“以后可能有用”而触发；仍支持 `/skill-forge` 显式调用。新建 skill 默认仍是显式调用型。
- **先澄清再动手**：先确认目的、触发与非触发、输入输出、约束和验收场景，再决定结构。
- **标准仓库默认交付**：新 skill 默认带 `README`、`LICENSE`、`CHANGELOG`、贡献指南、平台说明、PR 模板、requirements、安装器、校验器、测试与 CI；原型可以轻量，但必须明确标注，不冒充可发布版本。
- **跨平台基线**：面向 Linux 与 Windows，核心脚本使用 Python 3.10+ 标准库；Bash 只是可选兼容包装，不作为必需依赖。
- **可验证**：结构校验、跨平台约束、脚本检查、临时安装/重装测试、GitHub Actions 配置和行为验收分开执行，未验证项明确标注。
- **发布分轨**：默认单人轨，在获得授权且本地验证通过后直接提交并推送 `main`，CI 作为推送后信号；公开首发、多人协作和高风险改动保留功能分支、PR、CI 与评审的复杂发布轨。`gh` 只是复杂轨的可选加速器。
- **证据驱动演进**：单次观察不直接固化成规则；模板、校验器和核心规则按版本、失败案例和验收结果演进。
- **领域无关、诚实反馈**：项目事实放案例或参考文件；范围不可行、验证不足或触发边界危险时直接指出。

## 安装

要求：Python 3.10+（Linux 与 Windows 通用）。运行时只依赖标准库，不需要 Bash。

Linux（仓库根目录）：

```bash
python3 scripts/install.py
```

Windows（仓库根目录）：

```powershell
python scripts/install.py
```

默认安装到 DSH 用户技能目录 `~/.dsh/skills/skill-forge/`。安装器会先校验仓库，再在临时目录中校验待安装副本；已有安装会移动到 `DSH_SKILL_BACKUPS_DIR`（默认技能根目录同级的 `.skill-backups/`）中带时间戳的备份。个人数据目录 `~/.dsh/skill-forge/` 不会被修改。

自定义技能根目录：

```bash
python scripts/install.py --target-root /path/to/skills
```

`scripts/install.sh` 是可选的 Bash 包装；Windows 直接使用 `scripts/install.py`。如果目标仓库的 `requirements.txt` 含第三方 Python 依赖，可以加 `--install-deps` 调用 pip，或自行执行 `python -m pip install -r requirements.txt`（本仓库当前没有第三方依赖）。

安装完成后，如果 DSH 斜杠菜单没有出现 `/skill-forge`，重新加载或重启 DSH。

## 使用

以下请求不需要写 `/skill-forge`，任务目标明确时就会自动进入；需要强制入口或退出时，也可以显式调用。

```text
/skill-forge 帮我做一个 skill：把任意 Markdown 文档整理成适合公开分享的中文说明
```

```text
/skill-forge 审查已有 skill：找出触发边界、结构、安装和验证问题，先给建议再改
```

```text
/skill-forge 给现有 skill 补齐标准仓库、跨平台安装器、测试和 GitHub Actions
```

结束制作模式：`结束 skill-forge`、`停止 skill-forge` 或 `退出 skill-forge`。

### 工作方式

1. **澄清需求**：只问会改变结果的关键问题，形成 Skill Spec，写明平台、依赖与完成定义。
2. **确定结构**：选择触发策略、资源拆分、标准仓库文件与验收场景。
3. **生成骨架**：`scripts/scaffold_skill.py` 生成标准仓库、跨平台安装与校验脚本、测试和 CI，并初始化本地 Git 的 `main` 分支（不自动提交或推送）。
4. **编写内容**：定制 `SKILL.md`、参考文档、项目脚本和案例。
5. **验证**：运行结构/可移植性校验、Python 单测、安装与重装测试、生成后测试与行为验收。
6. **交付与发布**：列出路径、安装命令、已验证项、未验证项和限制；先确认授权。默认单人轨在本地验证通过后直接推 `main`；复杂发布轨走分支、PR、CI 与评审；不擅自公开或推送。

详细规则见 [`SKILL.md`](SKILL.md)；方法参考 `references/`。

## 仓库结构

```text
skill-forge/
├── SKILL.md
├── README.md
├── LICENSE
├── CHANGELOG.md
├── requirements.txt
├── .gitignore
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/validate.yml
├── docs/
│   ├── CONTRIBUTING.md
│   └── PLATFORMS.md
├── references/
├── scripts/
│   ├── install.py
│   ├── install.sh
│   ├── validate.sh
│   ├── scaffold_skill.py
│   └── validate_skill.py
├── templates/
├── cases/
└── tests/
```

## 工具脚本

### 生成标准骨架

```bash
python scripts/scaffold_skill.py \
  --name my-skill \
  --description "仅在用户明确调用 /my-skill 时启用的……" \
  --target /path/to/my-skill
```

默认生成显式调用型 skill；只有明确要求自动触发时才加 `--allow-auto`。目标目录必须不存在或为空；脚本不会覆盖已有仓库。骨架会初始化本地 Git（`main` 分支），但不会提交或推送。骨架含 TODO 占位，未经定制不能交付。

### 校验

基础结构校验（任意 skill 包或安装副本）：

```bash
python scripts/validate_skill.py --root /path/to/my-skill
```

标准仓库校验：

```bash
python scripts/validate_skill.py --root . --standard-repo
```

Linux/Windows 可移植性校验（隐含 `--standard-repo`）：

```bash
python scripts/validate_skill.py --root . --standard-repo --portable
```

若被校验的是显式调用型 skill，再追加 `--explicit-only`；`skill-forge` 自身是自动触发型，所以本仓库命令不带该参数。

`--portable` 额外检查：`docs/PLATFORMS.md`、安装器、测试、需求文件与版本固定、CI 的 ubuntu-latest + windows-latest 矩阵、Python 校验与测试命令、个人绝对路径和平台不可用路径；环境没有 Bash 时跳过 shell 语法检查并标注。该层保证仓库满足跨平台开发与验证契约，不代表已在每个平台实际运行。

仓库布局支持两种：根目录直接是技能（单技能仓库），或根目录没有 `SKILL.md`、技能放在 `skills/<name>/SKILL.md`（技能包仓库）。后一种会逐一检查每个技能的 `SKILL.md`、`README.md`、`LICENSE`、名称与目录一致性，根级 README 必须提到每个技能；标准仓库与可移植性检查只对根目录执行一次。

### 本地测试

```bash
python -m unittest discover -s tests -v
```

测试全部通过 Python 调用；覆盖校验器、可移植性反例、脚手架生成/安装/重装、个人数据隔离和生成后测试。

### 静态仓库与 CI

`validate.yml` 在 Ubuntu 与 Windows、Python 3.10 与 3.12 上执行校验和测试。2026-12-28 已在 GitHub Actions 实跑，4 个矩阵任务全部通过（run 52215825777）；之后改动以最新 Actions 结果为准。单人轨的 CI 在推送后运行，作为审计信号；复杂发布轨在 PR 中等待矩阵通过。平台现状见 [`docs/PLATFORMS.md`](docs/PLATFORMS.md)。

## 发布流程

- **单人轨（默认）**：适合个人或单维护者、低风险、无外部评审要求的改动。本地校验与测试通过并取得授权后，直接在 `main` 提交并推送；CI 在推送后运行，失败时修复或回退并报告。
- **复杂发布轨（保留）**：适合公开首发、多人协作或外部贡献、破坏性/高风险改动，以及需要独立评审的发布。流程为功能分支 → PR → CI → 评审 → 合并。
- `gh` 是复杂轨的可选加速器，不是单人轨的前置依赖；是否安装和登录 `gh` 按用户授权决定。
- **复盘（2026-12-31）**：一次已在本机完成的小更新走 PR 流程，从提交到合并约 25 分钟；CI 很快，主要耗时在缺少 `gh`、HTTP 408 与浏览器自动化。因此默认单人轨、保留复杂轨，同时保留本地强制验证标准。

## 个人数据与隐私

- `~/.dsh/skill-forge/craft-log.md` 记录跨 skill 可复用的制作经验；不随仓库分发。
- 不要提交用户画像、学习记录、密码、密钥、cookies、内部日志、私有地址或带个人信息的截图。
- 安装脚本不修改个人数据目录。

## 贡献

协作流程见 [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md)：默认单人轨直接推 `main`；外部贡献与复杂发布走功能分支、Pull Request、CI 与评审。

## 许可

MIT License，见 [`LICENSE`](LICENSE)。
