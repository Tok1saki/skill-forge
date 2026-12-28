#!/usr/bin/env python3
"""Install skill-forge into a DSH skills root on Linux or Windows.

Uses only the Python standard library. The existing installation is moved to a
timestamped backup outside the skills root before the new copy is swapped in.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_NAME = "skill-forge"
RUNTIME_FILES = ("SKILL.md", "README.md", "LICENSE", "CHANGELOG.md", "requirements.txt")
RUNTIME_DIRS = ("scripts", "references", "templates", "cases", "assets", "docs")
IGNORE_NAMES = {"__pycache__", ".pytest_cache", ".DS_Store", ".git", ".github", "tests", ".venv", "venv", "node_modules"}


def fail(message: str) -> "NoReturn":
    print(f"错误: {message}", file=sys.stderr)
    raise SystemExit(2)


def ignore_runtime(directory: str, names: list[str]) -> set[str]:
    ignored = {name for name in names if name in IGNORE_NAMES or name.endswith((".pyc", ".pyo"))}
    return ignored


def run_validator(repo_root: Path, target: Path, full: bool) -> None:
    validator = repo_root / "scripts" / "validate_skill.py"
    if not validator.is_file():
        fail(f"缺少校验脚本: {validator}")
    args = [sys.executable, str(validator), "--root", str(target)]
    if full:
        args.extend(["--standard-repo", "--portable"])
        text = (target / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = text.split("---", 2)[1] if text.startswith("---") else ""
        if re.search(r"(?m)^disable-model-invocation:\s*true\s*$", frontmatter):
            args.append("--explicit-only")
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        fail(f"校验失败:\n{detail}")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"安装 {SKILL_NAME} 到 DSH 技能目录（Linux/Windows 通用）。")
    parser.add_argument("--target-root", help="技能根目录（默认: DSH_SKILLS_DIR 或 ~/.dsh/skills）")
    parser.add_argument("--install-deps", action="store_true", help="安装 requirements.txt 中的 Python 依赖（默认不自动安装）")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    target_root = Path(args.target_root or os.environ.get("DSH_SKILLS_DIR") or (Path.home() / ".dsh" / "skills"))
    target_root = target_root.expanduser().resolve()

    for required in ("SKILL.md", "README.md", "LICENSE", "CHANGELOG.md", "scripts/validate_skill.py"):
        if not (repo_root / required).is_file():
            fail(f"仓库缺少 {required}")

    run_validator(repo_root, repo_root, full=True)

    target_root.mkdir(parents=True, exist_ok=True)
    target = target_root / SKILL_NAME
    backup_root = Path(os.environ.get("DSH_SKILL_BACKUPS_DIR") or (target_root.parent / ".skill-backups")).expanduser().resolve()
    stage = Path(tempfile.mkdtemp(prefix=f".{SKILL_NAME}-stage.", dir=str(target_root)))
    stage_skill = stage / SKILL_NAME
    try:
        stage_skill.mkdir()
        for name in RUNTIME_FILES:
            source = repo_root / name
            if source.is_file():
                shutil.copy2(source, stage_skill / name)
        for name in RUNTIME_DIRS:
            source = repo_root / name
            if source.is_dir():
                shutil.copytree(source, stage_skill / name, ignore=ignore_runtime)
        run_validator(repo_root, stage_skill, full=False)
        if args.install_deps:
            deps = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(repo_root / "requirements.txt")])
            if deps.returncode != 0:
                fail("依赖安装失败；现有安装未改动，可修复环境后重试")

        if target.exists() or target.is_symlink():
            backup_root.mkdir(parents=True, exist_ok=True)
            stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            backup = backup_root / f"{SKILL_NAME}.backup.{stamp}"
            counter = 1
            while backup.exists() or backup.is_symlink():
                backup = backup_root / f"{SKILL_NAME}.backup.{stamp}-{counter}"
                counter += 1
            shutil.move(str(target), str(backup))
            print(f"已备份现有技能目录: {backup}")
        stage_skill.replace(target)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    shutil.rmtree(stage, ignore_errors=True)

    print(f"安装完成: {target}")
    print(f"在 DSH 中使用 /{SKILL_NAME} 调用。个人数据目录 ~/.dsh/{SKILL_NAME}/ 未被修改。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
