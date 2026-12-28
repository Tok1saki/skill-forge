# 贡献指南

欢迎提交问题、工作流改进、校验规则、模板和案例。请保持改动聚焦，不要顺便重构无关文件。

## 分支与 Pull Request

除初始发布和仓库维护者的紧急修复外，所有改动建议通过功能分支和 Pull Request 合并：

1. 从 `main` 创建功能分支，例如 `feat/new-validator`、`fix/install-backup`、`docs/example`。
2. 在分支上完成改动并本地验证。
3. 推送分支后向 `main` 提交 Pull Request，说明动机、改动内容和验证方式。
4. 等待 `validate` CI 通过并完成评审后，使用 squash merge。
5. 合并后删除功能分支。

提交信息建议使用 Conventional Commits 风格，例如 `feat(templates): add case template`、`fix(install): quote target path`。

## 本地验证

在仓库根目录执行：

```bash
bash scripts/validate.sh --standard-repo
python3 -m unittest discover -s tests -v
```

校验安装脚本：

```bash
tmp="$(mktemp -d)"
bash scripts/install.sh --target-root "$tmp"
bash scripts/validate.sh --root "$tmp/skill-forge"
rm -rf "$tmp"
```

## 内容规则

- 主要文档使用中文；命令、报错、API 名和技术术语保留原文。
- 命令和参数必须与实际脚本或工具一致；写文档前先查看源码或 `--help`。
- 未被实际运行验证的内容必须明确标记“未验证”或“待确认”，不得写成已通过的结论。
- 新增脚本或校验规则要说明它防止哪类问题，并补充失败用例测试。
- 模板应当帮助制作出各有边界的 skill，而不是鼓励把所有功能塞进一个通用大模板。
- 任何新建 skill 的默认触发策略是显式调用；自动触发必须说明理由和风险。
- 案例包是可替换素材，不要把某个项目、模型或设备写成核心依赖。
- 反谄媚是硬规则：发现需求不可行、范围过大或验证不足时直接指出，不因压力改写事实。

## 隐私与数据

- 不要提交个人制作日志、用户画像、会话日志、密码、令牌、密钥、cookies、私有地址或内部日志。
- 安装和更新不会覆盖 `~/.dsh/skill-forge/` 下的个人数据；修改安装逻辑时也必须保持这一点。
- 发布到 GitHub 或其他平台前，确认仓库中没有不适宜公开的案例、路径或配置。

## 修改核心规则

`SKILL.md` 中的显式调用、先澄清、验证、诚实反馈、隐私和停止规则是核心约束。修改这些规则时，PR 中必须说明理由、可能的风险和对既有制作行为的影响。

## 检查清单

- [ ] 只改了与目标相关的文件
- [ ] 本地 `bash scripts/validate.sh --standard-repo` 通过
- [ ] `python3 -m unittest discover -s tests -v` 通过
- [ ] 安装脚本在临时目录中安装成功
- [ ] 文档中的命令和参数与实际实现一致
- [ ] 未验证的内容已明确标注
- [ ] 未包含个人数据、密钥或内部日志
