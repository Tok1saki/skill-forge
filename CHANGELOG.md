# 变更记录

本文件记录用户可见的改动。格式参考 Keep a Changelog，版本号使用语义化版本。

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
