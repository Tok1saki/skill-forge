# skill-forge

面向 DeepSeek Harness（DSH）与通用 `SKILL.md` 生态的**技能制作技能**（meta-skill）。它把“我想做一个能处理某类问题的 skill”这句话，推进成一份有清晰边界、可安装、可校验、可维护、可协作的技能包。

它只在用户明确调用 `/skill-forge` 时启动；不会在普通任务中自动开始造 skill，也不会替目标 skill 执行它的领域工作。

## 设计目标

- **显式调用**：`disable-model-invocation: true` 阻止模型自动加载；`/skill-forge` 是唯一正常入口。
- **先澄清再动手**：先确认目的、触发与非触发、输入输出、约束和验收场景，再决定结构。
- **反对模板堆砌**：简单 skill 保持精简，复杂 skill 才拆分 `references/`、`scripts/`、`cases/` 等资源。
- **可验证**：结构校验、脚本检查、临时安装测试、行为验收分开执行，未验证的内容明确标注。
- **领域无关**：通用方法放在核心，具体项目事实放在可替换的案例或参考文件中。
- **诚实反馈**：发现范围过大、触发条件危险、结构过度设计或要求不可验证时直接指出，不因用户情绪改答案。
- **持续演进**：可迁移的制作经验记录在个人数据目录，不进入仓库，也不因单次成功就固化成通用规则。
- **安全与隐私**：不生成包含密钥、cookies、内部日志或个人隐私的公开 skill 包。

## 安装

要求：Bash 与 Python 3（当前脚本只依赖标准库）。默认安装到 DSH 用户技能目录 `~/.dsh/skills/skill-forge/`。

```bash
git clone https://github.com/Tok1saki/skill-forge.git
cd skill-forge
bash scripts/install.sh
```

安装脚本是幂等的：已有 `skill-forge` 目录会先移动到技能根目录同级的 `.skill-backups/`（可用 `DSH_SKILL_BACKUPS_DIR` 覆盖）中带时间戳的备份目录，再写入新版本；备份不会放在技能根目录内，避免被 DSH 当作可用 skill 扫描。个人数据目录 `~/.dsh/skill-forge/` 不会被修改。

自定义技能根目录：

```bash
bash scripts/install.sh --target-root /path/to/skills
# 或者
DSH_SKILLS_DIR=/path/to/skills bash scripts/install.sh
```

更新已安装版本：

```bash
cd skill-forge
git pull
bash scripts/install.sh
```

安装完成后，如果 DSH 的斜杠菜单还没有出现 `/skill-forge`，重新加载或重启 DSH。

## 使用

新建 skill：

```text
/skill-forge 帮我做一个 skill：把任意 Markdown 文档整理成适合公开分享的中文说明
```

审查并改进已有 skill：

```text
/skill-forge 审查 ~/.dsh/skills/teach-me/：找出触发边界、结构和验证方面的问题，先给建议再改
```

打包成标准仓库：

```text
/skill-forge 给现有的 my-skill 补齐 README、安装脚本、校验脚本和 GitHub Actions，不改它的核心行为
```

结束制作模式：`结束 skill-forge`、`停止 skill-forge` 或 `退出 skill-forge`。

### 它会怎么工作

1. **澄清需求**：只问会改变结果的关键问题，形成一页以内的 Skill Spec。
2. **确定结构**：选择显式或自动触发策略、资源拆分和验收场景。
3. **生成骨架**：使用 `scripts/scaffold_skill.py` 创建标准仓库结构。
4. **编写内容**：定制 `SKILL.md`、参考文档、可选脚本和案例。
5. **验证**：运行结构校验、脚本检查、临时安装测试和可达的行为验收。
6. **交付**：给出路径、安装命令、已验证项、未验证项和限制。

详细规则在 [`SKILL.md`](SKILL.md) 中；工作方法参考 `references/` 下的文档。

## 仓库结构

```text
skill-forge/
├── SKILL.md
├── README.md
├── LICENSE
├── CHANGELOG.md
├── .gitignore
├── .github/workflows/validate.yml
├── docs/
│   └── CONTRIBUTING.md
├── references/
│   ├── skill-anatomy.md
│   ├── interview-and-spec.md
│   ├── validation-and-testing.md
│   └── evolution-and-collaboration.md
├── scripts/
│   ├── install.sh
│   ├── validate.sh
│   ├── scaffold_skill.py
│   └── validate_skill.py
├── templates/
│   ├── SKILL.md.tmpl
│   ├── README.md.tmpl
│   ├── LICENSE.tmpl
│   ├── CHANGELOG.md.tmpl
│   ├── CONTRIBUTING.md.tmpl
│   ├── validate.yml.tmpl
│   ├── install.sh.tmpl
│   ├── validate.sh.tmpl
│   └── .gitignore.tmpl
├── cases/
│   └── teach-me.md
└── tests/
    └── test_skill_forge.py
```

## 工具脚本

### 生成标准骨架

```bash
python3 scripts/scaffold_skill.py \
  --name my-skill \
  --description "仅在用户明确调用 /my-skill 时启用的……" \
  --target /path/to/my-skill
```

默认生成显式调用型 skill。只有用户明确要求自动触发时才使用 `--allow-auto`。目标目录必须不存在或为空；脚本不会覆盖已有仓库。

生成的骨架带有待填写的模板内容，不能未经定制直接交付。具体规则见 `SKILL.md` 第四步。

### 校验

校验仓库（含标准仓库文件）：

```bash
bash scripts/validate.sh --standard-repo
```

校验任意一个 skill 包目录或安装后的副本：

```bash
bash scripts/validate.sh --root /path/to/my-skill
```

显式调用类型强制检查：

```bash
python3 scripts/validate_skill.py --root /path/to/my-skill --explicit-only
```

`validate_skill.py` 检查：

- `SKILL.md`、`README.md`、`LICENSE` 存在且非空；
- frontmatter 中的 `name`、`description`、`disable-model-invocation` 与 `license`；
- `name` 符合 kebab-case 且与目录名一致；
- 显式调用模式下存在 `/skill-name` 入口说明；
- `SKILL.md` 不残留模板占位符；
- 脚本目录中的 shell 语法与 Python 语法；
- 标准仓库模式下额外检查 CHANGELOG、贡献指南、CI、安装与校验脚本。

### 本地测试

```bash
python3 -m unittest discover -s tests -v
```

### 安装到临时目录验证

```bash
tmp="$(mktemp -d)"
bash scripts/install.sh --target-root "$tmp"
bash scripts/validate.sh --root "$tmp/skill-forge"
rm -rf "$tmp"
```

## 个人数据与隐私

- `~/.dsh/skill-forge/craft-log.md` 用于记录跨 skill 可复用的制作经验；它不是必需文件，也不会随仓库分发。
- 不要把用户画像、学习记录、密码、密钥、cookies、内部日志或私有地址提交到公开仓库。
- 安装脚本不会修改个人数据目录。

## 贡献

协作流程见 [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md)：功能分支、Pull Request，CI 通过后合并。请保持改动聚焦，新增规则和模板要说明依据并补充验证。

## 许可

MIT License，见 [`LICENSE`](LICENSE)。
