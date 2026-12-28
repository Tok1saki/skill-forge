# 验证与测试

验证的目标是让“能用”有证据，而不是给交付物贴一个“已完成”的标签。分为结构、安装、行为三层；能自动化的自动化，不能自动化的明确标“未验证”。

## 1. 结构校验

使用本技能的校验脚本：

```bash
bash scripts/validate.sh --root /path/to/skill
```

标准仓库模式：

```bash
bash scripts/validate.sh --root /path/to/skill --standard-repo
```

实际检查项以脚本源码为准，至少覆盖：

- `SKILL.md`、`README.md`、`LICENSE` 存在且非空；
- YAML frontmatter 可解析出 `name`、`description`、`disable-model-invocation`、`license`；
- 名称是 kebab-case，且与目录名一致；
- 显式调用型 skill 含 `/skill-name` 入口说明；
- `SKILL.md` 不残留未替换的模板占位符；
- `scripts/` 中的 shell 脚本语法与 Python 脚本语法正确；
- 标准仓库模式还检查 CHANGELOG、贡献指南、CI、安装与校验脚本。

脚本不替代人工质量评审。结构通过不等于内容一定好。

## 2. 安装与打包校验

```bash
tmp="$(mktemp -d)"
bash scripts/install.sh --target-root "$tmp"
bash scripts/validate.sh --root "$tmp/<skill-name>"
```

还要检查：

- 安装后的目录包含 `SKILL.md`、README、LICENSE 以及 `SKILL.md` 引用的资源；
- 重复安装会备份旧目录，不静默覆盖；
- 个人数据目录（如 `~/.dsh/<skill-name>/`）不被修改；
- 安装脚本在没有网络、缺少可选目录时不会莫名失败；
- permission/executable bit 正确（尤其是 `scripts/*.sh`）。

如果项目提供 CI，在 CI 中运行与本地相同的校验和安装测试，避免“本地通过、CI 失败”。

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
- 已知限制和未验证项。

示例：

```text
已验证：
- bash scripts/validate.sh --standard-repo → 通过
- python3 -m unittest discover -s tests -v → 12 tests OK
- bootstrap install 到 /tmp/... → 通过

未验证：
- 真实外部 API 的端到端调用（无可用凭据）
```

不要把“检查过文件存在”写成“功能已验证”。不要把“看起来合理”写成“已通过”。

## 5. 反例测试：故意制造失败

校验脚本本身也应有失败用例，例如：

- 去掉 `disable-model-invocation: true` 时，`--explicit-only` 必须失败；
- 名称含大写/下划线或与目录不一致时必须失败；
- 保留模板占位符时必须失败；
- shell 脚本语法错误时必须失败；
- 缺少 README 或 LICENSE 时必须失败。

只测成功路径的校验器很可能是纸老虎。

## 6. 失败后的处理

1. 修复根因，不要只删掉失败的测试或降低校验标准。
2. 修复后重跑相关检查，并确认没有引入新的结构或安装问题。
3. 若失败由环境限制造成，记录限制、已做的替代检查以及手动验证步骤。
4. 如果发现是需求本身有问题，回到 Spec/用户确认，不要硬着头皮交付。
