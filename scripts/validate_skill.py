#!/usr/bin/env python3
"""Validate a skill package, a single-skill repository, or a skill bundle repository.

Only the Python standard library is required. The checks are layered:

* default: package structure and SKILL.md rules;
* --standard-repo: collaboration/repository deliverables and dependency declaration;
* --portable: Linux + Windows portability baseline (implies --standard-repo).

A repository root with ``SKILL.md`` is validated as a single skill. Otherwise
immediate ``skills/<name>/SKILL.md`` directories are treated as a skill bundle,
with repository-level files at the root and each skill checked as an installable
package.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
VERSION_HEADING_RE = re.compile(r"^##\s+\[?\d+\.\d+\.\d+\]?", re.MULTILINE)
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
# Developer-specific home paths are not portable. Placeholders such as
# /home/<user> are acceptable; concrete usernames are not.
POSIX_HOME_RE = re.compile(r"(?<![\w.])/(?:home|Users)/[A-Za-z0-9._-]+/")
WINDOWS_HOME_RE = re.compile(r"(?i)(?:[A-Za-z]:[\\/]Users[\\/][^\\/\s]+[\\/]|/mnt/[a-z]/Users/[^/\s]+/)")
REQUIREMENT_LINE_RE = re.compile(r"^[A-Za-z0-9_.-]+(?:\[[^\]]+\])?\s*(?:===?|~=|>=|<=|>|<)\s*[^#\s]+")

CORE_FILES = ("SKILL.md", "README.md", "LICENSE")
STANDARD_REPO_FILES = (
    "CHANGELOG.md",
    "requirements.txt",
    "docs/CONTRIBUTING.md",
    "docs/PLATFORMS.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/workflows/validate.yml",
    "scripts/install.py",
    "scripts/install.sh",
    "scripts/validate.sh",
    "scripts/validate_skill.py",
    ".gitignore",
)
PORTABLE_DOCS = ("docs/PLATFORMS.md",)
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}
TEXT_SUFFIXES = {
    ".md", ".txt", ".sh", ".py", ".yml", ".yaml", ".json", ".tmpl",
    ".ps1", ".cmd", ".bat", ".toml", ".cfg", ".ini", ".js", ".mjs",
    ".cjs", ".html", ".css", ".xml",
}


def add_error(errors: list[str], message: str) -> None:
    errors.append(message)


def iter_repo_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file() and not path.is_symlink():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        yield path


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


def check_scripts(root: Path, errors: list[str]) -> tuple[int, str]:
    count = 0
    bash = shutil.which("bash")
    shell_state = "checked" if bash else "skipped (bash not found)"
    scripts = sorted(path for path in (root / "scripts").rglob("*") if path.is_file()) if (root / "scripts").is_dir() else []
    for path in scripts:
        if path.suffix == ".sh":
            count += 1
            if not bash:
                continue
            result = subprocess.run(
                [bash, "-n", str(path)],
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
    return count, shell_state


def check_secrets_and_placeholders(root: Path, errors: list[str], portable: bool) -> None:
    for path in iter_repo_files(root):
        rel = path.relative_to(root)
        if path.is_symlink():
            if portable:
                add_error(errors, f"包含符号链接，Windows/压缩包中可能失效: {rel}")
            continue
        if path.suffix not in TEXT_SUFFIXES or any(part in ("templates", "cases") for part in rel.parts):
            continue
        text = read_text(path, errors)
        if text is None:
            continue
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                add_error(errors, f"疑似包含敏感内容（{label}）: {rel}")
        if path.name == "SKILL.md":
            for pattern in PLACEHOLDER_PATTERNS:
                if pattern.search(text):
                    add_error(errors, f"{rel} 仍包含未替换的模板占位符（TODO/{{...}}）")
                    break
        if portable and (POSIX_HOME_RE.search(text) or WINDOWS_HOME_RE.search(text)):
            add_error(errors, f"包含个人绝对路径（与具体机器绑定的用户目录），请改用 ~ / 环境变量 / 参数: {rel}")


def requirement_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    return lines


def check_dependencies(root: Path, errors: list[str], portable: bool, info: dict[str, str]) -> None:
    req_path = root / "requirements.txt"
    if req_path.is_file():
        text = read_text(req_path, errors) or ""
        lines = requirement_lines(text)
        info["requirements"] = str(len(lines))
        if portable:
            for line in lines:
                if line.startswith(("-r ", "--requirement ", "-e ", "--editable ")):
                    add_error(errors, f"requirements.txt 的间接/可编辑依赖需在仓库内可复现且固定版本: {line}")
                elif not REQUIREMENT_LINE_RE.match(line) or "==" not in line:
                    add_error(errors, f"requirements.txt 中依赖未固定版本（请使用 ==）: {line}")
    elif portable:
        add_error(errors, "缺少 dependencies 声明: requirements.txt（可只写注释，表示无第三方 Python 依赖）")
        info["requirements"] = "0"

    package_json = root / "package.json"
    if package_json.is_file():
        try:
            data = json.loads(read_text(package_json, errors) or "{}")
        except json.JSONDecodeError as exc:
            add_error(errors, f"package.json 不是合法 JSON: {exc}")
            data = {}
        has_deps = bool(data.get("dependencies") or data.get("devDependencies"))
        if portable and has_deps:
            locks = ("package-lock.json", "pnpm-lock.yaml", "yarn.lock")
            if not any((root / name).is_file() for name in locks):
                add_error(errors, "package.json 声明了 Node 依赖，但没有锁定文件（package-lock.json / pnpm-lock.yaml / yarn.lock）")


def check_workflow(root: Path, errors: list[str], portable: bool, info: dict[str, str]) -> None:
    workflow = root / ".github" / "workflows" / "validate.yml"
    if not workflow.is_file():
        return
    text = read_text(workflow, errors) or ""
    low = text.lower()
    if "validate_skill.py" not in text and "scripts/validate.sh" not in text:
        add_error(errors, "CI 工作流没有调用校验脚本")
    req_path = root / "requirements.txt"
    req_lines = requirement_lines(read_text(req_path, errors) or "") if req_path.is_file() else []
    if req_lines and "pip install -r requirements.txt" not in text:
        add_error(errors, "requirements.txt 有第三方依赖，但 CI 工作流没有安装 requirements.txt")
    package_json = root / "package.json"
    if package_json.is_file():
        try:
            data = json.loads(read_text(package_json, errors) or "{}")
        except json.JSONDecodeError:
            data = {}
        if data.get("dependencies") or data.get("devDependencies"):
            if not any(token in text for token in ("npm ci", "pnpm install --frozen-lockfile", "yarn install --frozen-lockfile")):
                add_error(errors, "Node 依赖已声明，但 CI 没有使用锁定的安装命令（npm ci / pnpm --frozen-lockfile / yarn --frozen-lockfile）")
    if portable:
        if "ubuntu-latest" not in low or "windows-latest" not in low:
            add_error(errors, "CI 工作流必须覆盖 Linux 与 Windows（应包含 ubuntu-latest 与 windows-latest）")
        if "validate_skill.py" not in text or "--portable" not in text:
            add_error(errors, "CI 工作流必须以 --portable 运行 validate_skill.py")
        if "unittest" not in text and "pytest" not in text and "npm test" not in text:
            add_error(errors, "CI 工作流没有运行自动化测试（unittest / pytest / npm test）")
        if "unittest discover" in text and "scripts/validate_skill.py" not in text:
            add_error(errors, "CI 中应通过 Python 入口调用 validate_skill.py，以兼容 Windows")


def discover_skills(root: Path) -> tuple[list[Path], bool]:
    """Return skill directories and whether this is a bundle repository."""
    if (root / "SKILL.md").is_file():
        return [root], False
    skills_root = root / "skills"
    if skills_root.is_dir():
        skills = sorted(
            child
            for child in skills_root.iterdir()
            if child.is_dir() and (child / "SKILL.md").is_file()
        )
        return skills, bool(skills)
    return [], False


def validate_skill_package(
    skill_dir: Path,
    root: Path,
    errors: list[str],
    explicit_only: bool,
) -> tuple[str, str]:
    """Validate one installable skill directory and return (name, mode)."""
    prefix = "" if skill_dir == root else skill_dir.relative_to(root).as_posix() + "/"
    for rel in CORE_FILES:
        path = skill_dir / rel
        if not path.is_file() or path.stat().st_size == 0:
            add_error(errors, f"缺少或为空: {prefix}{rel}")

    name = skill_dir.name
    mode = "未强制"
    skill_path = skill_dir / "SKILL.md"
    if skill_path.is_file():
        text = read_text(skill_path, errors)
        if text is not None:
            meta, body, issue = parse_frontmatter(text)
            if issue:
                add_error(errors, f"{prefix}SKILL.md: {issue}")
            elif meta is not None:
                name = meta.get("name", "")
                description = meta.get("description", "")
                flag = meta.get("disable-model-invocation", "")
                license_name = meta.get("license", "")
                mode = "显式调用" if flag == "true" else "自动/未禁用"
                if not name:
                    add_error(errors, f"{prefix}SKILL.md frontmatter 缺少 name")
                elif not NAME_RE.fullmatch(name):
                    add_error(errors, f"{prefix}SKILL.md frontmatter 的 name 必须是小写 kebab-case")
                elif name != skill_dir.name:
                    add_error(errors, f"{prefix}SKILL.md frontmatter name ({name}) 与目录名 ({skill_dir.name}) 不一致")
                if not description:
                    add_error(errors, f"{prefix}SKILL.md frontmatter 缺少 description")
                elif len(description) < 10:
                    add_error(errors, f"{prefix}SKILL.md frontmatter 的 description 太短，无法说明用途和触发方式")
                if flag not in ("true", "false"):
                    add_error(errors, f"{prefix}SKILL.md frontmatter 的 disable-model-invocation 必须是 true 或 false")
                if explicit_only and flag != "true":
                    add_error(errors, f"要求显式调用，但 {prefix}SKILL.md 未设置 disable-model-invocation: true")
                if not license_name:
                    add_error(errors, f"{prefix}SKILL.md frontmatter 缺少 license")
                if flag == "true" and name and f"/{name}" not in body:
                    add_error(errors, f"{prefix}显式调用型 SKILL.md 未写明入口 /{name}")
                readme = skill_dir / "README.md"
                if readme.is_file():
                    readme_text = read_text(readme, errors) or ""
                    if name and name not in readme_text:
                        add_error(errors, f"{prefix}README.md 未提及技能名称")
                    if flag == "true" and name and f"/{name}" not in readme_text:
                        add_error(errors, f"{prefix}README.md 未写明调用入口 /{name}")
    return name or skill_dir.name, mode


def validate(root: Path, explicit_only: bool, standard_repo: bool, portable: bool = False) -> tuple[list[str], dict[str, str]]:
    errors: list[str] = []
    info: dict[str, str] = {}
    standard_repo = standard_repo or portable

    if not root.is_dir():
        return [f"目录不存在: {root}"], info

    skill_dirs, is_bundle = discover_skills(root)
    if not skill_dirs:
        if (root / "skills").is_dir():
            add_error(errors, "未找到技能: skills/*/SKILL.md")
        else:
            add_error(errors, "缺少或为空: SKILL.md")
    elif is_bundle:
        for rel in ("README.md", "LICENSE"):
            path = root / rel
            if not path.is_file() or path.stat().st_size == 0:
                add_error(errors, f"标准仓库根目录缺少或为空: {rel}")

    names: list[str] = []
    modes: list[str] = []
    for skill_dir in skill_dirs:
        name, mode = validate_skill_package(skill_dir, root, errors, explicit_only)
        names.append(name)
        modes.append(mode)

    if standard_repo:
        for rel in STANDARD_REPO_FILES:
            path = root / rel
            if not path.is_file() or path.stat().st_size == 0:
                add_error(errors, f"标准仓库缺少或为空: {rel}")
        changelog = root / "CHANGELOG.md"
        if changelog.is_file():
            text = read_text(changelog, errors) or ""
            if not VERSION_HEADING_RE.search(text):
                add_error(errors, "CHANGELOG.md 至少需要一个语义化版本标题（如 ## [1.0.0] - YYYY-MM-DD）")
        readme = root / "README.md"
        if readme.is_file():
            text = read_text(readme, errors) or ""
            if "scripts/install.py" not in text and "scripts/install.sh" not in text:
                add_error(errors, "标准仓库 README 缺少安装说明（scripts/install.py 或 scripts/install.sh）")
            if "scripts/validate_skill.py" not in text and "scripts/validate.sh" not in text:
                add_error(errors, "标准仓库 README 缺少验证说明（scripts/validate_skill.py 或 scripts/validate.sh）")
            if is_bundle:
                for name in names:
                    if name and name not in text:
                        add_error(errors, f"标准仓库 README 未提及技能 {name}")
        if portable:
            platforms = root / "docs/PLATFORMS.md"
            if platforms.is_file():
                ptext = read_text(platforms, errors) or ""
                if "linux" not in ptext.lower() or "windows" not in ptext.lower():
                    add_error(errors, "docs/PLATFORMS.md 必须明确覆盖 Linux 与 Windows")
                if not ptext.strip():
                    add_error(errors, "docs/PLATFORMS.md 为空")
                for pattern in PLACEHOLDER_PATTERNS:
                    if pattern.search(ptext):
                        add_error(errors, "docs/PLATFORMS.md 仍包含未替换的模板标记（TODO/{{...}}）")
                        break
            tests = root / "tests"
            if not tests.is_dir() or not any(tests.glob("test_*.py")):
                add_error(errors, "缺少自动化测试: tests/test_*.py")
            check_dependencies(root, errors, portable, info)
            check_workflow(root, errors, portable, info)

    script_count = 0
    shell_state = "checked"
    script_roots = [root] + (skill_dirs if is_bundle else [])
    for script_root in script_roots:
        count, state = check_scripts(script_root, errors)
        script_count += count
        if "skipped" in state:
            shell_state = state
    check_secrets_and_placeholders(root, errors, portable)

    if names:
        info["name"] = ", ".join(names)
        info["mode"] = modes[0] if len(set(modes)) == 1 else "混合"
    else:
        info["name"] = root.name
        info["mode"] = "未强制"
    info["layout"] = "技能仓库（多技能）" if is_bundle else "单技能包/仓库"
    info["skills"] = str(len(skill_dirs))
    info["scripts"] = str(script_count)
    info["shell_syntax"] = shell_state
    info["standard_repo"] = "是" if standard_repo else "否"
    info["portable"] = "是" if portable else "否"
    return errors, info


def main() -> int:
    # Windows 控制台可能是 cp1252/cp936；中文诊断不能因编码不同让校验器本身崩溃。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="校验 skill 包或 GitHub-ready skill 仓库。")
    parser.add_argument("--root", default=".", help="要校验的 skill 目录（默认: 当前目录）")
    parser.add_argument("--explicit-only", action="store_true", help="强制要求 disable-model-invocation: true")
    parser.add_argument("--standard-repo", action="store_true", help="要求标准仓库交付文件与依赖声明")
    parser.add_argument("--portable", action="store_true", help="在标准仓库基础上强制 Linux+Windows 跨平台基线（隐含 --standard-repo）")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    errors, info = validate(root, args.explicit_only, args.standard_repo, args.portable)
    if errors:
        print(f"校验失败: {root}", file=sys.stderr)
        for item in errors:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(f"校验通过: {root}")
    print(
        "布局: {layout}；技能数: {skills}；名称: {name}；触发模式: {mode}；脚本数: {scripts}；标准仓库: {standard_repo}；"
        "跨平台基线: {portable}；Shell 语法: {shell_syntax}".format(**info)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
