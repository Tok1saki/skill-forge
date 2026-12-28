#!/usr/bin/env python3
"""Create a standardized, publish-ready skill repository skeleton."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

TEMPLATE_FILES = {
    "SKILL.md.tmpl": "SKILL.md",
    "README.md.tmpl": "README.md",
    "requirements.txt.tmpl": "requirements.txt",
    "LICENSE.tmpl": "LICENSE",
    "CHANGELOG.md.tmpl": "CHANGELOG.md",
    "CONTRIBUTING.md.tmpl": "docs/CONTRIBUTING.md",
    "PLATFORMS.md.tmpl": "docs/PLATFORMS.md",
    "PR_TEMPLATE.md.tmpl": ".github/PULL_REQUEST_TEMPLATE.md",
    "validate.yml.tmpl": ".github/workflows/validate.yml",
    "install.py.tmpl": "scripts/install.py",
    "install.sh.tmpl": "scripts/install.sh",
    "validate.sh.tmpl": "scripts/validate.sh",
    "test_skill.py.tmpl": "tests/test_skill.py",
    ".gitignore.tmpl": ".gitignore",
}


def fail(message: str) -> None:
    print(f"错误: {message}", file=sys.stderr)
    raise SystemExit(2)


def render(template: str, values: dict[str, str]) -> str:
    result = template
    for key, value in values.items():
        result = result.replace("{{" + key + "}}", value)
    # GitHub Actions expressions use ${{ ... }} and must survive rendering.
    leftover = re.search(r"(?<!\$)\{\{[^{}\n]+\}\}", result)
    if leftover:
        fail(f"模板中存在未替换的占位符: {leftover.group(0)}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="生成标准 skill 仓库骨架。默认生成显式调用型 skill。"
    )
    parser.add_argument("--name", required=True, help="skill 名称（小写 kebab-case，需与目标目录名一致）")
    parser.add_argument("--description", required=True, help="frontmatter 使用的 description")
    parser.add_argument("--target", required=True, help="目标技能目录（必须不存在或为空）")
    parser.add_argument("--allow-auto", action="store_true", help="生成自动触发型 skill（默认显式调用）")
    parser.add_argument("--author", help="LICENSE 中的版权持有者（默认: The <name> Authors）")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="日期（默认: 今天，YYYY-MM-DD）")
    args = parser.parse_args()

    name = args.name.strip()
    if not NAME_RE.fullmatch(name):
        fail("--name 必须是小写 kebab-case，例如 my-skill")
    description = args.description.strip()
    if len(description) < 10:
        fail("--description 太短；至少说明用途、触发方式与适用边界")
    if "\n" in description:
        fail("--description 不能包含换行（可拆成简洁的一句话说明）")

    target = Path(args.target).expanduser().resolve()
    if target.name != name:
        fail(f"目标目录名 ({target.name}) 必须与 skill 名称 ({name}) 一致")
    if target.exists():
        if not target.is_dir():
            fail(f"目标路径已存在且不是目录: {target}")
        if any(target.iterdir()):
            fail(f"目标目录非空，拒绝覆盖: {target}；请指定新的路径")
    else:
        target.mkdir(parents=True)

    script_dir = Path(__file__).resolve().parent
    skill_root = script_dir.parent
    templates_dir = skill_root / "templates"
    if not templates_dir.is_dir():
        fail(f"找不到模板目录: {templates_dir}")

    explicit_only = not args.allow_auto
    author = args.author or f"The {name} Authors"
    if explicit_only:
        trigger_rules = (
            f"- 只有用户明确调用 `/{name}`，或明确说“用 {name} 处理/创建/审查……”时，"
            "才进入本 skill 的工作模式。\n"
            "- 普通问答、任务执行、代码修改或排错，即使话题与 description 相关，也不得自动切换；"
            "本 skill 的 `disable-model-invocation: true` 禁止模型自动加载。\n"
            f"- 用户说“结束 {name}”“停止 {name}”或“退出 {name}”时立即退出，回到普通模式。\n"
            "- 不确定用户是否在调用本 skill 时，只问一句确认，不要直接开始。"
        )
        usage_note = (
            f"本 skill 为**显式调用型**：只有在用户明确输入 `/{name}`（或明确说“用 {name} ……”）时才会启用。"
            "普通问答和项目任务不会自动触发；用户说“结束/停止/退出”时立即退出。"
        )
    else:
        trigger_rules = (
            "- 当用户请求与 frontmatter 的 description 相符时启用本 skill；不要仅因出现局部关键词就启用。\n"
            "- 不要接管与目标无关的普通任务；无法判断是否需要启用时，先问一句确认。\n"
            "- 本 skill 使用 `disable-model-invocation: false`；只有用户明确要求自动触发时才使用此模式。\n"
            "- 用户说“停止”“退出”“不用这个 skill”时立即退出，回到普通模式。"
        )
        usage_note = (
            "本 skill 为**自动触发型**：模型可以在用户请求与 description 相符时加载本 skill。"
            "如果当前环境提供用户入口，也可以显式调用；用户说“停止/退出”时退出。"
        )
    values = {
        "NAME": name,
        "DESCRIPTION": description,
        "DESCRIPTION_YAML": json.dumps(description, ensure_ascii=False),
        "AUTHOR": author,
        "YEAR": args.date[:4],
        "DATE": args.date,
        "INVOCATION": f"/{name}",
        "DISABLE_MODEL_INVOCATION": "true" if explicit_only else "false",
        "TRIGGER_POLICY_ZH": "显式调用" if explicit_only else "自动触发",
        "TRIGGER_RULES_ZH": trigger_rules,
        "USAGE_NOTE_ZH": usage_note,
        "IS_EXPLICIT_BOOL": "True" if explicit_only else "False",
        "EXPLICIT_ONLY_FLAG_SUFFIX": " --explicit-only" if explicit_only else "",
    }

    created: list[Path] = []
    for template_name, relative in TEMPLATE_FILES.items():
        template_path = templates_dir / template_name
        if not template_path.is_file():
            fail(f"缺少模板: {template_path}")
        output_path = target / relative
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            render(template_path.read_text(encoding="utf-8"), values),
            encoding="utf-8",
        )
        if relative in ("scripts/install.py", "scripts/install.sh", "scripts/validate.sh"):
            output_path.chmod(0o755)
        created.append(output_path)

    source_validator = script_dir / "validate_skill.py"
    if not source_validator.is_file():
        fail(f"找不到校验脚本: {source_validator}")
    target_scripts = target / "scripts"
    target_scripts.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_validator, target_scripts / "validate_skill.py")
    (target_scripts / "validate_skill.py").chmod(0o644)
    created.append(target_scripts / "validate_skill.py")

    for relative in ("references/.gitkeep", "cases/.gitkeep", "assets/.gitkeep", "templates/.gitkeep"):
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    # A standard skill repository should already be a Git repository with a
    # main branch; publishing is still an explicit, separate human action.
    if shutil.which("git"):
        init = subprocess.run(
            ["git", "init", "-b", "main"],
            cwd=str(target),
            capture_output=True,
            text=True,
        )
        if init.returncode != 0:
            # Older Git does not support -b. Retry with the portable form.
            subprocess.run(["git", "init"], cwd=str(target), check=False, capture_output=True, text=True)
            subprocess.run(["git", "symbolic-ref", "HEAD", "refs/heads/main"], cwd=str(target), check=False, capture_output=True, text=True)
    else:
        print("提示: 未找到 git；仓库尚未初始化。安装后可自行运行 git init。", file=sys.stderr)

    print(f"骨架已生成: {target}")
    print(f"触发策略: {'显式调用' if explicit_only else '自动触发'}")
    print("下一步:")
    print("  1. 阅读 SKILL.md 和 README.md，按 Skill Spec 替换所有模板占位内容。")
    print("  2. 补充需要的 references/、scripts/、cases/ 或 templates/。")
    print("  3. 运行: python scripts/validate_skill.py --root . --standard-repo --portable")
    print("  4. 运行: python -m unittest discover -s tests -v")
    print("  5. 在临时目录测试安装: python scripts/install.py --target-root /tmp/skills-test")
    print("  6. Windows 使用同样命令（python 代替 python3）；CI 推送后才会真正运行。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
