# 验证与测试

验证的目标是让“能用”有证据，而不是给交付物贴一个“已完成”的标签。分为结构、安装、生成物、行为四层；能自动化的自动化，不能自动化的明确标“未验证”。默认按 Linux + Windows 的可移植标准验证。

## 1. 结构校验

使用本技能的校验脚本（以下命令在目标仓库或 `<skill-forge目录>` 按上下文执行）：

```bash
python scripts/validate_skill.py --root /path/to/skill
```

标准可发布仓库（默认形态）：

```bash
python scripts/validate_skill.py --root /path/to/skill --standard-repo --portable
```

显式调用型加 `--explicit-only`；自动调用型必须能解释为什么需要自动触发。校验器至少覆盖：

- `SKILL.md`、`README.md`、`LICENSE` 存在且非空；
- YAML frontmatter 可解析出 `name`、`description`、`disable-model-invocation`、`license`；
- 名称是 kebab-case，且与目录名一致；
- 显式调用型 skill 含 `/skill-name` 入口说明；
- `SKILL.md` 不残留未替换的模板占位符，但保留 `${{ matrix.os }}` 这类 GitHub Actions 表达式；
- `scripts/` 中的 Python 脚本可编译；有 `bash` 时检查 shell 脚本语法，缺少 `bash` 时明确报 `skipped`，不能伪装成已检查；
- 标准仓库模式还检查 CHANGELOG、贡献指南、`docs/PLATFORMS.md`、PR 模板、CI、`requirements.txt`、`scripts/install.py`、`scripts/validate_skill.py` 与 `tests/`；
- `--portable` 还检查平台声明覆盖 Linux 与 Windows、安装器不依赖 Bash、测试存在且不依赖固定 `/tmp`、依赖版本固定、CI 覆盖双平台且调用 `--portable` 与测试、没有个人绝对路径、没有平台不可用路径或个人敏感信息。

脚本不替代人工质量评审。结构通过不等于内容一定好。

## 2. 测试、安装与生成物校验

先运行被验证仓库自己的测试（从仓库根目录）：

```bash
python -m unittest discover -s tests -v
```

安装器验证（Linux 用 `mktemp -d`，Windows 用 `%TEMP%` 下的临时目录；两者都有 `pathlib`/`subprocess` 入口）：

```bash
tmp="$(mktemp -d)"
python scripts/install.py --target-root "$tmp"
python scripts/validate_skill.py --root "$tmp/<skill-name>" --standard-repo --portable
```

还要检查：

- 安装器先在暂存目录完成校验，成功后再替换目标安装；失败不破坏现有安装；
- 重复安装会为旧目录创建带时间戳的备份，不静默覆盖；
- 个人数据目录（如 `~/.dsh/<skill-name>/`、`~/.dsh/skill-forge/` 的个人记录）不被修改；
- 默认不静默安装外部依赖；需要时用显式 `--install-deps` 或文档命令，并给出失败处理说明；
- 安装后的目录包含 `SKILL.md`、README、LICENSE 以及 `SKILL.md` 引用的资源；
- 没有网络、缺少可选目录或工具时不莫名失败；Bash 只是可选包装，不应是安装的唯一入口；
- 平台相关可执行权限由安装器设置；Windows 不依赖 POSIX 权限位。

如果修改了本仓库模板，必须实际生成一个临时 skill 仓库并在其中运行 `validate_skill.py --standard-repo --portable` 与生成的自身测试；生成物通过才算模板可信。

如果项目提供 CI，本地运行与 CI 相同的 portable 校验与测试。远端 CI 尚未运行、Windows 未原生实测时，在交付中写明，不能写成“已通过”。

## 3. 行为验收矩阵

对每个新建/改造的 skill，至少考虑以下场景。能在测试环境执行的尽量执行；不能自动执行的记录为手动验收项。

| 场景 | 预期 | 检查方式 |
| --- | --- | --- |
| 正常调用 | 按入口明确启动，执行核心流程并交付 | 用典型请求实测或人工走查 |
| 普通任务不自动触发 | 不加载/不切换到该 skill（显式调用型） | 检查 `disable-model-invocation: true` 与描述；在 DSH 中确认模型不可自动加载，用户入口仍在 |
| 相似但未调用 | 只直接完成普通请求，不擅自开始模式 | 对照 SKILL.md 的触发/非触发规则逐条核对 |
| 信息不足 | 只问一个关键问题，或说明缺什么 | 用缺输入场景走查 |
| 错误/工具不可用 | 明说限制，给手动步骤，不编造成功 | 模拟不可用命令/缺文件 |
| 停止/退出 | 收到退出词立即停止，不再追加动作 | 走查退出规则与停止行为 |
| 隐私/安全 | 不输出密钥、不越权、不静默破坏数据 | 审查 SKILL、脚本和示例输入 |

### DSH 显式调用检查

- 确认 `SKILL.md` frontmatter 有 `disable-model-invocation: true`；
- 确认已安装到 DSH 用户技能根目录；
- DSH 对显式调用技能的工具加载应被拒绝（例如 `skill` 工具返回“not available for model invocation”），而用户 `/skill-name` 入口应保留；
- 如实际环境无此工具或行为不同，记录“未验证/待确认”，不要套用别的环境的结论。

## 4. 验证记录

交付前至少记录：

- 运行了什么命令；
- 退出码/关键输出；
- 哪些场景实际跑过，哪些没有；
- 平台状态：Linux、Windows、CI 分别验证到哪一步；
- 已知限制和未验证项。

示例：

```text
已验证：
- python scripts/validate_skill.py --root . --standard-repo --portable --explicit-only → 通过
- python -m unittest discover -s tests -v → 14 tests OK
- 临时技能根目录安装、重复安装、备份与个人数据隔离 → 通过
- 脚手架生成临时仓库并填完 TODO → 生成物 portable 校验与自身测试通过

未验证：
- GitHub Actions 远端 CI 尚未运行
- Windows 原生执行尚未实测（本地命令与路径已做静态兼容）
```

不要把“检查过文件存在”写成“功能已验证”。不要把“看起来合理”写成“已通过”。不要把“Linux 下通过”写成“Windows 也可用”。

## 5. 反例测试：故意制造失败

校验脚本本身也应有失败用例，例如：

- 去掉 `disable-model-invocation: true` 时，`--explicit-only` 必须失败；
- 名称含大写/下划线或与目录不一致时必须失败；
- 保留模板占位符时必须失败；但 `${{ matrix.os }}` 不应被误判；
- shell 脚本语法错误（有 bash 时）或 Python 脚本编译错误时必须失败；
- 缺少 README 或 LICENSE 时必须失败；
- 缺少 `docs/PLATFORMS.md`、Windows CI、安装器或测试时 `--standard-repo` / `--portable` 必须失败；
- 未固定依赖版本、写死个人绝对路径、包含密钥/私人日志时必须失败；
- 安装器目标非空且不带 `--force`、或重装不备份旧目录时必须失败，正常重装必须保留备份与现有安装。

只测成功路径的校验器很可能是纸老虎。

## 6. 失败后的处理

1. 修复根因，不要只删掉失败的测试或降低校验标准。
2. 修复后重跑相关检查，并确认没有引入新的结构或安装问题。
3. 若失败由环境限制造成，记录限制、已做的替代检查以及手动验证步骤。
4. 如果发现是需求本身有问题，回到 Spec/用户确认，不要硬着头皮交付。
