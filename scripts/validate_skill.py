#!/usr/bin/env python3
"""Validate a skill package or standard skill repository.

Only the Python standard library is required.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PLACEHOLDER_PATTERNS = [
    re.compile(r"\{\{[^{}\n]+\}\}"),
    re.compile(r"<!--\s*TODO\b", re.IGNORECASE),
    re.compile(r"^\s*TODO\s*:", re.IGNORECASE | re.MULTILINE),
]
SECRET_PATTERNS = [
    ("私钥", re.compile(r"-----BEGIN (?:RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
]

CORE_FILES = ("SKILL.md", "README.md", "LICENSE")
STANDARD_REPO_FILES = (
    "CHANGELOG.md",
    "docs/CONTRIBUTING.md",
    ".github/workflows/validate.yml",
    "scripts/install.sh",
    "scripts/validate.sh",
    ".gitignore",
)
TEXT_SUFFIXES = {".md", ".txt", ".sh", ".py", ".yml", ".yaml", ".json", ".tmpl"}


def add_error(errors: list[str], message: str) -> None:
    errors.append(message)


def read_text(path: Path, errors: list[str]) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        add_error(errors, f"无法读取 {path}: {exc}")
        return None


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, "SKILL.md 必须以 --- 开头的 YAML frontmatter"
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None, text, "SKILL.md 的 frontmatter 缺少结束的 ---"

    values: dict[str, str] = {}
    for raw in lines[1:end]:
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif value[:1] in "\"'":
            value = value[1:]
        values[key] = value
    return values, "\n".join(lines[end + 1 :]), None


def check_scripts(root: Path, errors: list[str]) -> int:
    count = 0
    scripts = sorted(path for path in (root / "scripts").rglob("*") if path.is_file()) if (root / "scripts").is_dir() else []
    for path in scripts:
        if path.suffix == ".sh":
            count += 1
            result = subprocess.run(
                ["bash", "-n", str(path)],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout).strip()
                add_error(errors, f"shell 脚本语法错误: {path.relative_to(root)}: {detail}")
        elif path.suffix == ".py":
            count += 1
            text = read_text(path, errors)
            if text is None:
                continue
            try:
                compile(text, str(path), "exec")
            except SyntaxError as exc:
                add_error(errors, f"Python 脚本语法错误: {path.relative_to(root)}: {exc}")
    return count


def check_secrets_and_placeholders(root: Path, errors: list[str]) -> None:
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if ".git" in path.parts:
            continue
        text = read_text(path, errors)
        if text is None:
            continue
        rel = path.relative_to(root)
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                add_error(errors, f"疑似包含敏感内容（{label}）: {rel}")
        if rel == Path("SKILL.md"):
            for pattern in PLACEHOLDER_PATTERNS:
                if pattern.search(text):
                    add_error(errors, "SKILL.md 仍包含未替换的模板占位符（TODO/{{...}}）")
                    break


def validate(root: Path, explicit_only: bool, standard_repo: bool) -> tuple[list[str], dict[str, str]]:
    errors: list[str] = []
    info: dict[str, str] = {}

    if not root.is_dir():
        return [f"目录不存在: {root}"], info

    for rel in CORE_FILES:
        path = root / rel
        if not path.is_file() or path.stat().st_size == 0:
            add_error(errors, f"缺少或为空: {rel}")
    if standard_repo:
        for rel in STANDARD_REPO_FILES:
            path = root / rel
            if not path.is_file() or path.stat().st_size == 0:
                add_error(errors, f"标准仓库缺少或为空: {rel}")
        workflow = root / ".github/workflows/validate.yml"
        if workflow.is_file():
            text = read_text(workflow, errors) or ""
            if "scripts/validate.sh" not in text:
                add_error(errors, "CI 工作流没有调用 scripts/validate.sh")
        readme = root / "README.md"
        if readme.is_file():
            text = read_text(readme, errors) or ""
            if "scripts/install.sh" not in text:
                add_error(errors, "标准仓库 README 缺少 scripts/install.sh 安装说明")
            if "scripts/validate.sh" not in text:
                add_error(errors, "标准仓库 README 缺少 scripts/validate.sh 验证说明")

    skill_path = root / "SKILL.md"
    info["name"] = root.name
    info["mode"] = "显式调用" if explicit_only else "未强制"
    if skill_path.is_file():
        text = read_text(skill_path, errors)
        if text is not None:
            meta, body, issue = parse_frontmatter(text)
            if issue:
                add_error(errors, issue)
            elif meta is not None:
                name = meta.get("name", "")
                description = meta.get("description", "")
                flag = meta.get("disable-model-invocation", "")
                license_name = meta.get("license", "")
                info["name"] = name or root.name
                info["mode"] = "显式调用" if flag == "true" else "自动/未禁用"
                if not name:
                    add_error(errors, "frontmatter 缺少 name")
                elif not NAME_RE.fullmatch(name):
                    add_error(errors, "frontmatter 的 name 必须是小写 kebab-case")
                elif name != root.name:
                    add_error(errors, f"frontmatter name ({name}) 与目录名 ({root.name}) 不一致")
                if not description:
                    add_error(errors, "frontmatter 缺少 description")
                elif len(description) < 10:
                    add_error(errors, "frontmatter 的 description 太短，无法说明用途和触发方式")
                if flag not in ("true", "false"):
                    add_error(errors, "frontmatter 的 disable-model-invocation 必须是 true 或 false")
                if explicit_only and flag != "true":
                    add_error(errors, "要求显式调用，但 SKILL.md 未设置 disable-model-invocation: true")
                if not license_name:
                    add_error(errors, "frontmatter 缺少 license")
                if flag == "true" and name and f"/{name}" not in body:
                    add_error(errors, f"显式调用型 SKILL.md 未写明入口 /{name}")
                readme = root / "README.md"
                if readme.is_file():
                    readme_text = read_text(readme, errors) or ""
                    if name and name not in readme_text:
                        add_error(errors, "README.md 未提及技能名称")
                    if flag == "true" and name and f"/{name}" not in readme_text:
                        add_error(errors, f"README.md 未写明调用入口 /{name}")

    script_count = check_scripts(root, errors)
    check_secrets_and_placeholders(root, errors)
    info["scripts"] = str(script_count)
    info["standard_repo"] = "是" if standard_repo else "否"
    return errors, info


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 skill 包或标准 skill 仓库的结构与关键规则。")
    parser.add_argument("--root", default=".", help="要校验的 skill 目录（默认: 当前目录）")
    parser.add_argument("--explicit-only", action="store_true", help="强制要求 disable-model-invocation: true")
    parser.add_argument("--standard-repo", action="store_true", help="要求标准仓库交付文件")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    errors, info = validate(root, args.explicit_only, args.standard_repo)
    if errors:
        print(f"校验失败: {root}", file=sys.stderr)
        for item in errors:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(f"校验通过: {root}")
    print(
        "名称: {name}；触发模式: {mode}；脚本数: {scripts}；标准仓库: {standard_repo}".format(
            **info
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
