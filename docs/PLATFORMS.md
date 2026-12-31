# 平台与依赖

## 支持范围

- **Linux**：支持，使用 Python 3.10+。核心脚本不要求 Bash；`scripts/install.sh` 与 `scripts/validate.sh` 只是可选 Bash 包装。
- **Windows**：支持 Windows 10/11，使用 Python 3.10+；不需要 Bash。用 `python scripts/install.py` 和 `python scripts/validate_skill.py`。
- **macOS 与其他平台**：未声明支持；不得把 Linux/Windows 已测等同于这些平台已验证。

## 运行时依赖

- Python 3.10 及以上，仅依赖标准库（`requirements.txt` 中只有注释）。
- 测试使用标准库 `unittest`，不需要 pytest。
- Node.js 不是运行时依赖。Git 只用于仓库版本控制；`scaffold_skill.py` 在找不到 Git 时会提示但不会伪造 Git 仓库。

## 本地验证

Linux（`python3`）或 Windows（`python`）通用，在仓库根目录执行：

```bash
python scripts/validate_skill.py --root . --standard-repo --portable
python -m unittest discover -s tests -v
```

验证安装、重装与个人数据隔离（两者都由测试自动在临时目录中完成）：

```bash
python scripts/install.py --target-root /tmp/skills-test
```

Windows 上把临时根目录换成 `%TEMP%\skills-test`。安装器只校验和复制技能文件，不修改个人数据目录。

## CI 与验证状态

- `.github/workflows/validate.yml` 在 `ubuntu-latest` 与 `windows-latest`、Python 3.10 与 3.12 上运行校验和测试。
- 本地 Linux 验证：2026-12-31 由本轮 2.2.0 开发执行；结构校验与 19 项单元测试通过。
- Windows 与 GitHub Actions：2026-12-28 的 `validate` 远端 CI（run 52215825777，commit `f954506`）在 `ubuntu-latest` / `windows-latest` × Python 3.10 / 3.12 的 4 个矩阵任务全部通过；2026-12-31 的 2.2.0 改动通过单人轨推送 `main`，推送后的 CI 状态以 GitHub Actions 最新 run 为准。Windows 原生执行范围是 GitHub Actions 中的 Python 校验与测试，macOS 和其他平台仍未声明支持。

## 已知限制

- 生成的 skill 对外部程序（如 Office、LibreOffice、浏览器、Node.js）的依赖需要由目标仓库自行在 `docs/PLATFORMS.md` 声明和验证；本仓库的跨平台校验只覆盖 Python 标准库与仓库结构，不能证明外部程序的跨平台可用性。
- `.sh` 兼容包装只在有 Bash 的环境中可运行；Windows 请使用 Python 入口。
- 检查 shell 语法在网络或环境缺少 Bash 时会被跳过，结果中会注明跳过原因。
