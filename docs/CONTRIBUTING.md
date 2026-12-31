# 贡献指南

欢迎提交问题、工作流改进、校验规则、模板和真实 dogfood 结果。请保持改动聚焦，不要顺便重构无关文件。

## 支持边界

本仓库声明支持 Linux 与 Windows 的开发、维护和使用，运行时依赖 Python 3.10+ 标准库。新增平台、依赖或外部工具前，先更新 [`PLATFORMS.md`](PLATFORMS.md)，说明安装、验证状态和缺失时的行为。

## 发布轨：默认单人轨，保留复杂发布轨

先确认授权：只有维护者或用户明确要求提交、推送或发布时，才执行远程写入；未授权时只做本地改动与验证。

### 单人轨（默认）

适用：个人或单维护者、低风险、无外部评审要求的改动，例如文档、规则、校验与常规修复。

1. 直接在 `main` 上修改，不新建分支。
2. 完成本地验证（见下方“本地验证”一节）。
3. 检查 `git diff` 与 `git status`，按 Conventional Commits 提交。
4. 推送 `main`；本地落后远端时先 `git pull --ff-only`，禁止用 force push 掩盖冲突。
5. CI 在推送后运行，是审计信号，不是推送的前置门；失败时尽快修复或回退并告知。

单人轨不跳过本地校验、测试和改动涉及的安装/生成物检查。若 `main` 受保护或推送被拒，不要绕过保护，改用复杂发布轨或说明阻塞。

### 复杂发布轨（保留）

适用：公开首发、多人协作或外部贡献、破坏性/高风险改动、需要独立评审或用户明确要求 PR 的改动。外部贡献者请走此轨：

1. 从 `main` 创建功能分支，例如 `feat/new-validator`、`fix/install-backup`、`docs/example`。
2. 在分支上完成改动，同时更新受影响的模板、文档与测试。
3. 推送分支后向 `main` 提交 Pull Request，按 `.github/PULL_REQUEST_TEMPLATE.md` 写明动机、改动和验证方式。
4. 等待 Linux 与 Windows、Python 3.10 与 3.12 的 `validate` CI 全部通过并完成评审后，按仓库约定合并（squash merge、merge commit 或 rebase）。
5. 合并后删除功能分支。

`gh` 是复杂轨的可选加速器，单人轨不依赖。复杂轨缺少 `gh` 或未登录时，先做短时间盒配置尝试；仍不可用时提交已推送分支、compare 链接和“未创建 PR”的说明，不把浏览器自动化当作首选。HTTP 408 可用 `git -c http.version=HTTP/1.1 push` 重试一次，仍失败则报告。

提交信息建议使用 Conventional Commits，例如 `feat(templates): add standard repo checks`、`fix(install): preserve old install on dependency failure`。

## 本地验证

在仓库根目录执行（Linux 通常用 `python3`，Windows 用 `python`）：

```bash
python scripts/validate_skill.py --root . --standard-repo --portable
python -m unittest discover -s tests -v
```

测试安装、重装与备份（路径两平台通用，Windows 可改用 `%TEMP%`）：

```bash
python scripts/install.py --target-root /tmp/skills-test
python scripts/install.py --target-root /tmp/skills-test
```

安装器会在临时目录创建校验副本并验证后再替换；测试结束后自行清理临时目录。

如果修改了模板，还要在临时目录运行脚手架并跑生成后的仓库测试：

```bash
python scripts/scaffold_skill.py --name sample-skill --description "Sample skill used for local verification only." --target /tmp/sample-skill
```

然后按生成仓库的 `SKILL.md` 填掉 TODO，执行：

```bash
cd /tmp/sample-skill
python scripts/validate_skill.py --root . --standard-repo --portable
python -m unittest discover -s tests -v
```

Windows 上把 `/tmp/...` 换成一个临时目录路径即可。不要在仓库里保留这些临时产物。

## 质量标准

- 校验器新增规则必须配失败用例；校验器自身测试不得依赖 Bash 或固定 `/tmp`。
- 模板生成的仓库应当能通过 `--portable` 校验；不得只让“本仓库”通过而生成物失败。
- CI 必须覆盖 Linux 与 Windows；端口/路径使用 `pathlib`，命令用 `sys.executable`。
- 未被实际运行验证的内容明确标为“未验证/待确认”；Windows 原生执行在首次 CI 前不能写成已通过。
- 新规则要说明它防止哪类问题、适用边界和可能的误报。
- 不把具体项目、模型或设备写成核心依赖；案例放 `cases/`。
- 发现需求不可行、范围过大或验证不足时直接指出，不因压力改写事实。

## 隐私与数据

- 不要提交个人制作日志、用户画像、会话日志、密码、令牌、密钥、cookies、私有地址或内部日志。
- 安装和更新不会覆盖 `~/.dsh/skill-forge/` 下的个人数据；修改安装逻辑时保持这一点。
- 发布到 GitHub 或其他平台前，确认仓库中没有不适宜公开的案例、路径或配置。

## 修改核心规则

`SKILL.md` 中的触发策略（本技能自动触发但仅限 skill 制作/维护任务，新建 skill 默认显式调用）、先澄清、标准仓库默认、验证、发布分轨、诚实反馈、隐私和停止规则是核心约束。修改这些规则时，单人轨在提交说明与 CHANGELOG 中记录理由、风险和对既有技能的影响；复杂轨在 PR 中补充说明。

## 检查清单

- [ ] 只改了与目标相关的文件
- [ ] 已确认发布授权与轨道（单人轨或复杂发布轨）
- [ ] `python scripts/validate_skill.py --root . --standard-repo --portable` 通过
- [ ] `python -m unittest discover -s tests -v` 通过
- [ ] 若修改模板：生成的新仓库也通过 portable 校验与生成后测试
- [ ] 安装/重装/备份与个人数据隔离测试通过
- [ ] 单人轨的 CI 失败已处理，或复杂轨的 PR CI 与评审已通过
- [ ] 文档命令与实现一致，未验证项明确标注
- [ ] 未包含个人数据、密钥或内部日志
