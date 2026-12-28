# 贡献指南

欢迎提交问题、工作流改进、校验规则、模板和真实 dogfood 结果。请保持改动聚焦，不要顺便重构无关文件。

## 支持边界

本仓库声明支持 Linux 与 Windows 的开发、维护和使用，运行时依赖 Python 3.10+ 标准库。新增平台、依赖或外部工具前，先更新 [`PLATFORMS.md`](PLATFORMS.md)，说明安装、验证状态和缺失时的行为。

## 分支与 Pull Request

除初始发布与维护者紧急修复外，改动通过功能分支和 Pull Request 合并：

1. 从 `main` 创建功能分支，例如 `feat/new-validator`、`fix/install-backup`、`docs/example`。
2. 完成改动，同时更新受影响的模板、文档与测试。
3. 推送后向 `main` 提交 Pull Request，按 `.github/PULL_REQUEST_TEMPLATE.md` 写明动机、改动和验证方式。
4. 等待 Linux 与 Windows、Python 3.10 与 3.12 的 `validate` CI 全部通过并完成评审，再 squash merge。
5. 合并后删除功能分支。

提交信息建议使用 Conventional Commits，例如 `feat(templates): add standard repo checks`、`fix(install): preserve old install on dependency failure`。

## 本地验证

在仓库根目录执行（Linux 通常用 `python3`，Windows 用 `python`）：

```bash
python scripts/validate_skill.py --root . --standard-repo --portable --explicit-only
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
python scripts/validate_skill.py --root . --standard-repo --portable --explicit-only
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

`SKILL.md` 中的显式调用、先澄清、标准仓库默认、验证、诚实反馈、隐私和停止规则是核心约束。修改这些规则时，PR 必须说明理由、风险和对既有技能的影响，并在 CHANGELOG 记录用户可见变化。

## 检查清单

- [ ] 只改了与目标相关的文件
- [ ] `python scripts/validate_skill.py --root . --standard-repo --portable --explicit-only` 通过
- [ ] `python -m unittest discover -s tests -v` 通过
- [ ] 若修改模板：生成的新仓库也通过 portable 校验与生成后测试
- [ ] 安装/重装/备份与个人数据隔离测试通过
- [ ] 文档命令与实现一致，未验证项明确标注
- [ ] 未包含个人数据、密钥或内部日志
