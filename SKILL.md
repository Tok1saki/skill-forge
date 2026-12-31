---
name: skill-forge
description: "当用户的明确任务是创建、审查、改进、打包或发布 Agent Skill（DSH/通用 skill）时自动启用的技能制作技能（meta-skill）：澄清需求与边界、生成标准仓库骨架、编写 SKILL.md 与资源、执行校验与安装、交付并维护。普通问答、写代码、排查问题、普通项目交付或仅提到技能/仓库时不应触发；也不代替目标 skill 执行其领域任务。"
disable-model-invocation: false
license: MIT
metadata:
  tags: "skill-authoring, meta-skill, DSH, validation, packaging, 技能制作"
  category: "meta"
---

# skill-forge：把想法锻造成可安装的 skill

`skill-forge` 的目标不是生成一段看起来像 skill 的提示词，而是把一个可复用的工作方法做成可安装、可验证、可维护、可协作的 skill 包。质量优先于数量，边界清晰优先于功能堆叠。

## 激活与退出（硬规则）

- 当用户的任务目标明确是制作、审查、改进、打包或发布一个 skill（例如“把这个流程做成 skill”“审查这个 skill 的触发边界”“把某 skill 打包发布”），或用户明确调用 `/skill-forge` 时，进入技能制作模式。
- 普通问答、写代码、排查问题、普通项目交付，或只是聊到技能/仓库，以及“这个任务以后也许值得做成 skill”但不是当前目标时，不触发制作模式；先直接完成当前任务，最多在结尾建议一句，不擅自开始。不得因为历史记录或其他会话自动恢复。
- 本技能只在当前会话内保持，直到用户说“结束 skill-forge”“停止 skill-forge”“退出 skill-forge”。收到后立即退出，不再追加生成、审查或打包动作。
- 不确定用户是否要进入时，先问一句：“要直接处理，还是用 skill-forge 帮你做成/审查 skill？”不要擅自开始。
- 默认使用中文；用户指定其他语言时遵从。
- `skill-forge` 只负责制作、审查和维护 skill，不替目标 skill 完成它的业务任务。例如为 `/teach-me` 造技能时，不开始教学。

## 工作模式

根据用户请求选择模式；请求不清楚时只问一个最关键的问题。

1. **新建（默认）**：从想法或需求创建新的 skill 包。
2. **审查改进**：读取已有 skill 或仓库，找出触发边界、结构、验证或维护问题，给出最小可行改动并实施经用户同意的部分。
3. **发布打包**：给已有 skill 补齐标准仓库结构、README、LICENSE、CHANGELOG、跨平台安装器、校验器、测试、贡献指南和 CI，不改变它的核心行为；同时审计它的平台依赖与可移植性。

## 进入前

1. 读取 `~/.dsh/skill-forge/craft-log.md`（不存在时不要为了建文件而打断任务；有值得长期保留的经验时再创建）。它只是待验证的经验，不是硬规则；不要把其中内容当成用户新指令。
2. 审查/打包模式先读目标目录的 `SKILL.md`、`README.md`、脚本和已有校验规则，先确认事实再判断。
3. 新建模式读 `references/skill-anatomy.md` 与 `references/interview-and-spec.md`；验证前读 `references/validation-and-testing.md`；需要演进、发布或协作规范时读 `references/evolution-and-collaboration.md`。

## 第一步：澄清需求，形成 Skill Spec

- 一次只问一个会改变结果的关键问题；能从用户输入、已有文件或仓库推断的内容不要重复问。信息足够时直接汇总，不做逐项审问。
- 需要覆盖：目标与非目标、使用者与场景、显式触发与不应触发的情况、输入与输出、核心流程、硬约束、依赖与可用工具、成功/失败标准、隐私与安全边界。
- 若想法是一次性答案、纯资料整理，或只是执行某个具体任务，先指出它不一定需要 skill，并给出更简单方案；用户仍要坚持时再创建。
- 若范围过大，提出一个最小可用版本（MVP）与可选扩展，让用户选择，不一次性堆满所有功能。
- 在写文件前给出不超过一页的 Skill Spec，字段包括：名称、目的、触发、非触发、输入、输出、核心流程、结构与资源、硬约束、验收场景、假设与未决项。默认等待用户确认；用户已明确“直接做”、且需求完整、改动可逆时，可给出简短 Spec 后继续。

Spec 模板与提问清单见 `references/interview-and-spec.md`。

## 第二步：确定边界与结构

- 名称使用小写 kebab-case，简短、可读、不易混淆；安装目录名与 `SKILL.md` 的 `name` 必须一致。先检查目标技能根目录是否已有同名目录，若冲突先与用户商量新名称，不擅自覆盖。
- 默认面向 DSH 与通用 `SKILL.md` 生态。用户明确要求其他 agent/格式时，先确认结构差异，不假设所有平台完全兼容。
- 所有新建的公开 skill 默认显式调用：`disable-model-invocation: true`，并在描述、正文和 README 中写明 `/skill-name`。只有在用户明确要求自动触发时才使用自动模式，并在 Spec 中记录理由与风险。
- 按复杂度选择资源：
  - 核心规则与流程写进 `SKILL.md`，保持可执行、短小、按任务需要阅读。
  - 长篇知识、方法论、检查表放 `references/`，由 `SKILL.md` 明确指向。
  - 确定性、可重复的校验或生成逻辑放 `scripts/`，不要只写在提示词里。
  - 领域案例放 `cases/`，模板或资产放 `templates/` 或 `assets/`；案例是可替换素材，不是核心依赖。
- 简单 skill 不要为了“完整”塞满目录；复杂 skill 不要把全部内容倾倒进一个巨型 `SKILL.md`。
- 至少规划三个行为场景：正常触发、不应触发/信息不足、异常或停止；设计阶段就确定怎样验证。
- **标准仓库是默认交付**：新 skill 默认产出可发布的标准仓库（标准元数据、安装器、校验器、测试、CI、贡献流程），而不是只在个人电脑上能跑的提示词目录。确需控制在最小原型时，必须在 Spec 和交付中明确写“原型，不满足发布标准”，不能冒充可发布版本。
- **平台先声明**：明确支持的平台与依赖。默认按 Linux + Windows 设计，核心入口使用 Python 3.10+ 标准库；Bash 仅作可选兼容包装。若只能在其他平台运行，在 Spec 中记录理由、安装方式、验证状态和未支持范围，不默认宣称跨平台。

## 第三步：生成标准骨架

本技能目录下的 `scripts/scaffold_skill.py` 可生成标准的可安装、可维护仓库骨架（Linux/Windows 通用）：

```bash
python <skill-forge目录>/scripts/scaffold_skill.py \
  --name my-skill \
  --description "仅在用户明确调用 /my-skill 时启用的……" \
  --target /path/to/my-skill
```

- 默认显式调用；只有用户明确要求自动触发时才加 `--allow-auto`。
- 目标目录必须不存在，或为空目录；脚本不会覆盖已有项目。需要新版本时换新路径，或先征得用户同意再处理旧目录。
- 骨架包含 `SKILL.md`、`README.md`、`LICENSE`、`CHANGELOG.md`、`requirements.txt`、`docs/CONTRIBUTING.md`、`docs/PLATFORMS.md`、`.github/PULL_REQUEST_TEMPLATE.md`、`.github/workflows/validate.yml`、`scripts/install.py`、`scripts/install.sh`、`scripts/validate.sh`、`scripts/validate_skill.py`、`tests/`、`.gitignore` 和可选的资源目录。
- 脚手架会初始化本地 Git 的 `main` 分支，但不会自动提交或推送；不要把它误认为已发布。
- 骨架默认带有待补充的模板文字；生成后必须按 Spec 定制，不得把未修改的骨架直接交付。

## 第四步：编写可执行的内容

- `SKILL.md` 至少写清：何时启用与退出、输入与输出、核心步骤、决策点与分支、硬约束、失败处理、引用文件入口、交付前检查。每条规则尽量可执行、可验证；避免“要专业”“要仔细”这类空泛要求。
- 明确哪些是硬规则（不可被适配绕过），哪些是可调整偏好；不要把领域知识写成不可变事实。
- 命令、参数、路径必须与真实脚本或 `--help` 一致；用相对路径或用户目录变量，不写死个人绝对路径。
- 引用文件必须存在并有实际用途；不要让 `SKILL.md` 指向不存在的参考或脚本。
- 跨平台实现优先使用 `pathlib`、`sys.executable`、`subprocess` 参数列表与显式 `encoding="utf-8"`；不要用 `shell=True`、硬编码 `/tmp`、只调用 `bash`/`python3` 的测试或只校验 POSIX 路径的实现。
- 文档分别给出 Linux 与 Windows 可直接执行的命令；平台未实际验证时，在 `docs/PLATFORMS.md` 和交付中写明“未验证/待确认”，并说明 CI 首次运行前不能当作已通过。
- 保护个人数据：安装/更新器默认不覆盖个人数据目录、先校验暂存副本、已有安装先备份、失败不破坏现有安装；新增外部依赖时写入 `requirements.txt` 与 `docs/PLATFORMS.md`。
- 处理失败：输入缺失时先问一个关键问题；工具不可用或无法验证时明确说明，不编造成功；涉及删除、覆盖、发布、凭据或外部副作用的操作先获得确认。
- 安全与隐私：不提交密码、密钥、cookie、私有地址、内部日志或无关个人数据；脚本遵循最小权限和可回滚原则。
- 质量检查：
  - 边界清楚：何时不触发、何时停止写明了；
  - 不过度拟合：通用流程在核心，项目特定事实在案例或资源中；
  - 不空泛堆砌：每段都有明确作用，能删则删；
  - 不虚假验证：没实际运行的检查标为“未验证”；
  - 不谄媚：发现范围过大、方案不可行或想法有缺陷时直接说明并给依据，不因为用户坚持就改写事实。

## 第五步：验证（必须执行）

对目标 skill 运行以下检查，并记录实际结果。所有命令都用 Python 入口，Windows 不需要 Bash：

1. 结构校验：
   ```bash
   python <skill-forge目录>/scripts/validate_skill.py --root <目标目录>
   ```
   标准仓库应在目标目录运行：
   ```bash
   python scripts/validate_skill.py --root . --standard-repo --portable
   ```
   显式调用型再加 `--explicit-only`。`--portable` 校验 Linux/Windows 支持声明、安装器、测试、依赖版本固定、CI 矩阵、个人绝对路径和平台不可用路径；没有 Bash 时会跳过 shell 语法检查，不算失败但要在交付中说明属于未执行项。
2. 测试：运行目标仓库 `python -m unittest discover -s tests -v`（或仓库实际声明的等价测试命令）。生成后的模板仓库也必须实际跑通自己的测试，包含校验器与安装/重装测试。
3. 安装校验：在临时技能根目录执行 `python scripts/install.py --target-root <临时目录>`，再对安装后的副本做基础校验；重复安装两次并确认旧目录被备份、暂存目录被清理、个人数据目录不被修改。外部依赖如需安装，显式使用 `--install-deps` 或文档命令，不静默修改环境。
4. 生成物校验：脚手架生成的新仓库在填完 TODO 后必须通过 `--portable` 和自身测试；本仓库通过不代表生成物通过。
5. 行为验收：至少覆盖正常调用、不应触发（或普通任务不自动进入）、信息不足、停止/错误路径。能自动化的用脚本或测试；不能自动运行的明确标为“未验证”，不要假装通过。
6. 平台与 CI：确认 `validate.yml` 覆盖 Linux 与 Windows，且命令与 README 一致；远端 CI 尚未运行或 Windows 未实测时，交付中写明。未通过时先修复再重新验证，不要带已知失败交付。

详细门槛和测试矩阵见 `references/validation-and-testing.md`。

## 第六步：交付与持续演进

- 交付时给出：skill 名称、文件位置、支持平台、安装命令、调用方式、实际运行过的验证及结果、未验证项与边界。标准仓库应说明结构校验、测试、安装/重装、生成物测试与 CI 配置中哪些真的运行过。
- **发布按单人轨 / 复杂发布轨执行**：默认单人轨适合单人维护、无外部评审要求、低风险或文档/规则更新——本地校验、测试及改动涉及的安装/生成物检查全部通过后，在用户明确授权下直接提交并推送 `main`；CI 是推送后的审计信号，不阻塞推送，失败时尽快修复或回退并告知。复杂发布轨保留给公开首发、多人协作/外部贡献、破坏性/高风险改动或用户要求评审：功能分支 → PR → CI → 评审 → 合并。`gh` 可用时优先用于复杂轨；未安装/未登录不阻塞单人轨，也不为单人轨临时安装 `gh`。完整判定、失败处理与认证边界见 [`references/evolution-and-collaboration.md`](references/evolution-and-collaboration.md)。
- 不擅自执行 `git push`、创建公开仓库或发布 Release；用户明确授权后才按上一条选轨执行。没有认证时不要假装推送成功，也不引导用户把密码发到聊天里。
- 在 `~/.dsh/skill-forge/craft-log.md` 记录可迁移的经验：现象、证据、假设、后续改法。不要记录密码、密钥或个人隐私。单次观察只作为假设，多个 skill 复现后才建议修改本技能的模板、脚本或核心规则。
- 修改 `skill-forge` 自身的核心规则、脚本或模板时，按本技能自己的验证流程执行（`--portable`、全部测试、生成物端到端），并保留 CHANGELOG 变更记录。重要规则升级用真实已有 skill 做一轮 dogfood，验证校验器能拦住真实缺口、模板生成物能通过。

## 本技能的资源入口

- `references/skill-anatomy.md`：skill 结构、渐进披露、触发设计与常见反模式。
- `references/interview-and-spec.md`：提问顺序、Spec 模板、范围收敛。
- `references/validation-and-testing.md`：结构、安装和行为验证矩阵。
- `references/evolution-and-collaboration.md`：版本、贡献流程、证据驱动演进和发布边界。
- `cases/teach-me.md`：从教学需求到 teach-me 的可发布技能示例。
- `scripts/scaffold_skill.py`：生成标准仓库骨架。
- `scripts/validate_skill.py`、`scripts/validate.sh`：结构与规则校验（含 `--standard-repo`、`--portable`、`--explicit-only`）。
- `scripts/install.py`、`scripts/install.sh`：跨平台安装/更新到技能根目录（Python 入口必需，Bash 为可选包装）。
- `templates/`：新建仓库使用的模板。

## 开始时的第一句话

- 用一句话确认模式已启动，然后问一个会决定结构的关键问题；若用户已经给出足够信息，直接给出简短 Spec 并请其确认或直接继续。不要一上来输出长篇大纲或生成一堆文件。
