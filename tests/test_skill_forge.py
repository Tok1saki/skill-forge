#!/usr/bin/env python3
"""Cross-platform tests for skill-forge: validator, scaffold, installer, CI contract."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def run(command: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(cwd or REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


def validate(root: Path, *flags: str) -> subprocess.CompletedProcess[str]:
    return run([PYTHON, str(REPO_ROOT / "scripts" / "validate_skill.py"), "--root", str(root), *flags])


def copy_repo(destination: Path) -> Path:
    target = destination / "skill-forge"
    shutil.copytree(REPO_ROOT, target)
    return target


def scaffold(target: Path, name: str, *extra: str) -> subprocess.CompletedProcess[str]:
    return run(
        [
            PYTHON,
            str(REPO_ROOT / "scripts" / "scaffold_skill.py"),
            "--name",
            name,
            "--description",
            "Sample skill used by the scaffold tests. Only explicit invocation is allowed.",
            "--target",
            str(target),
            "--author",
            "Test Author",
            "--date",
            "2026-01-02",
            *extra,
        ]
    )


def fill_skill_todos(target: Path) -> None:
    skill = target / "SKILL.md"
    skill.write_text(re.sub(r"<!-- TODO[^\n]*-->\n?", "", skill.read_text(encoding="utf-8")), encoding="utf-8")


class ValidatorTests(unittest.TestCase):
    def test_repository_validates_as_portable_standard_repo(self) -> None:
        result = validate(REPO_ROOT, "--standard-repo", "--portable")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("跨平台基线: 是", result.stdout)

    def test_skill_forge_self_is_auto_with_bounded_trigger(self) -> None:
        text = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("disable-model-invocation: false", text)
        self.assertIn("自动启用", text)
        self.assertIn("普通问答", text)

    def test_release_policy_documents_solo_default_and_complex_track(self) -> None:
        for name in (
            "SKILL.md",
            "README.md",
            "docs/CONTRIBUTING.md",
            "references/evolution-and-collaboration.md",
        ):
            text = (REPO_ROOT / name).read_text(encoding="utf-8")
            self.assertIn("单人轨", text, name)
            self.assertIn("复杂发布轨", text, name)
            self.assertIn("main", text, name)

    def test_validator_rejects_missing_skill_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            (repo / "SKILL.md").unlink()
            result = validate(repo, "--portable")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SKILL.md", result.stderr)

    def test_validator_rejects_todo_left_in_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            skill = repo / "SKILL.md"
            skill.write_text(skill.read_text(encoding="utf-8") + "\n<!-- TODO: fill me -->\n", encoding="utf-8")
            result = validate(repo, "--portable")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("占位符", result.stderr)

    def test_portable_check_rejects_missing_platform_doc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            (repo / "docs" / "PLATFORMS.md").unlink()
            result = validate(repo, "--portable")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("PLATFORMS.md", result.stderr)

    def test_portable_check_rejects_missing_windows_ci_runner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            workflow = repo / ".github" / "workflows" / "validate.yml"
            workflow.write_text(workflow.read_text(encoding="utf-8").replace("windows-latest", "ubuntu-latest"), encoding="utf-8")
            result = validate(repo, "--portable")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("windows-latest", result.stderr)

    def test_portable_check_rejects_unpinned_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            with (repo / "requirements.txt").open("a", encoding="utf-8") as handle:
                handle.write("\nrequests>=2.0\n")
            result = validate(repo, "--portable")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("固定版本", result.stderr)

    def test_portable_check_rejects_personal_absolute_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            with (repo / "docs" / "PLATFORMS.md").open("a", encoding="utf-8") as handle:
                private_path = "/" + "home/" + "alice" + "/private-project"
                handle.write(f"\n示例路径: {private_path}\n")
            result = validate(repo, "--portable")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("个人绝对路径", result.stderr)

    def test_explicit_only_check_rejects_auto_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            skill = repo / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            text = re.sub(r"(?m)^disable-model-invocation:.*$", "disable-model-invocation: false", text, count=1)
            skill.write_text(text, encoding="utf-8")
            result = validate(repo, "--portable", "--explicit-only")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("disable-model-invocation: true", result.stderr)

    def test_portable_validation_skips_optional_bash_when_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_bin = Path(tmp) / "empty-bin"
            empty_bin.mkdir()
            env = os.environ.copy()
            env["PATH"] = str(empty_bin)
            result = run(
                [
                    PYTHON,
                    str(REPO_ROOT / "scripts" / "validate_skill.py"),
                    "--root",
                    str(REPO_ROOT),
                    "--standard-repo",
                    "--portable",
                ],
                env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("skipped (bash not found)", result.stdout)

    def test_bundle_repository_validates_nested_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            (repo / "SKILL.md").unlink()
            skill = repo / "skills" / "sample-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: sample-skill\n"
                "description: \"仅在用户明确调用 /sample-skill 时启用的样例技能。\"\n"
                "disable-model-invocation: true\n"
                "license: MIT\n"
                "---\n\n# Sample\n\n用户明确调用 /sample-skill 时启动。\n",
                encoding="utf-8",
            )
            (skill / "README.md").write_text("# sample-skill\n\n入口 /sample-skill。\n", encoding="utf-8")
            (skill / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            with (repo / "README.md").open("a", encoding="utf-8") as handle:
                handle.write("\n技能：sample-skill\n")
            result = validate(repo, "--standard-repo", "--portable", "--explicit-only")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("多技能", result.stdout)
            self.assertIn("sample-skill", result.stdout)

    def test_bundle_repository_rejects_nested_skill_with_wrong_directory_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            (repo / "SKILL.md").unlink()
            skill = repo / "skills" / "wrong-dir"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: sample-skill\n"
                "description: \"仅在用户明确调用 /sample-skill 时启用的样例技能。\"\n"
                "disable-model-invocation: true\n"
                "license: MIT\n"
                "---\n\n# Sample\n\n入口 /sample-skill。\n",
                encoding="utf-8",
            )
            (skill / "README.md").write_text("# sample-skill\n\n入口 /sample-skill。\n", encoding="utf-8")
            (skill / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            with (repo / "README.md").open("a", encoding="utf-8") as handle:
                handle.write("\n技能：sample-skill\n")
            result = validate(repo, "--standard-repo", "--portable", "--explicit-only")
            self.assertNotEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("与目录名", result.stderr)


class ScaffoldTests(unittest.TestCase):
    def test_scaffold_creates_portable_explicit_skill_after_filling_todos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-skill"
            result = scaffold(target, "sample-skill")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            required = [
                "README.md", "LICENSE", "CHANGELOG.md", "requirements.txt",
                "docs/CONTRIBUTING.md", "docs/PLATFORMS.md",
                ".github/PULL_REQUEST_TEMPLATE.md", ".github/workflows/validate.yml",
                "scripts/install.py", "scripts/install.sh", "scripts/validate.sh", "scripts/validate_skill.py",
                "tests/test_skill.py",
            ]
            for name in required:
                self.assertTrue((target / name).is_file(), name)
            skill_text = (target / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: true", skill_text)
            self.assertIn("/sample-skill", skill_text)
            self.assertNotIn("{{", skill_text)
            self.assertIn("<!-- TODO", skill_text)
            readme = (target / "README.md").read_text(encoding="utf-8")
            self.assertIn("Linux", readme)
            self.assertIn("Windows", readme)
            self.assertIn("--portable --explicit-only", readme)
            workflow = (target / ".github/workflows/validate.yml").read_text(encoding="utf-8")
            self.assertIn("ubuntu-latest", workflow)
            self.assertIn("windows-latest", workflow)
            self.assertIn("--portable --explicit-only", workflow)
            self.assertIn("${{ matrix.os }}", workflow)

            # The unfinished skeleton must be rejected.
            result = validate(target, "--portable", "--explicit-only")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("占位符", result.stderr)

            fill_skill_todos(target)
            result = validate(target, "--portable", "--explicit-only")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("2026", (target / "LICENSE").read_text(encoding="utf-8"))

            generated_tests = run([PYTHON, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=target)
            self.assertEqual(generated_tests.returncode, 0, generated_tests.stderr + generated_tests.stdout)

            if shutil.which("git"):
                head = (target / ".git" / "HEAD").read_text(encoding="utf-8").strip()
                self.assertEqual(head, "ref: refs/heads/main")

    def test_scaffold_supports_auto_mode_only_when_requested(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "auto-skill"
            result = scaffold(target, "auto-skill", "--allow-auto")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            skill_text = (target / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: false", skill_text)
            self.assertNotIn("{{", skill_text)
            self.assertNotIn("--portable --explicit-only", (target / "README.md").read_text(encoding="utf-8"))
            fill_skill_todos(target)
            result = validate(target, "--portable")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_scaffold_documents_default_solo_and_complex_tracks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-skill"
            result = scaffold(target, "sample-skill")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            readme = (target / "README.md").read_text(encoding="utf-8")
            contributing = (target / "docs/CONTRIBUTING.md").read_text(encoding="utf-8")
            for label, text in (("README", readme), ("CONTRIBUTING", contributing)):
                self.assertIn("单人轨", text, label)
                self.assertIn("复杂发布轨", text, label)
                self.assertIn("main", text, label)

    def test_scaffold_rejects_non_empty_and_mismatched_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-skill"
            target.mkdir()
            (target / "keep.txt").write_text("do not overwrite", encoding="utf-8")
            result = scaffold(target, "sample-skill")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("拒绝覆盖", result.stderr)
            self.assertTrue((target / "keep.txt").exists())

            other = Path(tmp) / "wrong-name"
            result = scaffold(other, "sample-skill")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("必须与 skill 名称", result.stderr)


class InstallerTests(unittest.TestCase):
    def test_installer_into_temporary_root_and_reinstall_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            result = run([PYTHON, "scripts/install.py", "--target-root", str(root)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            installed = root / "skill-forge"
            self.assertTrue((installed / "SKILL.md").is_file())
            self.assertTrue((installed / "scripts" / "validate_skill.py").is_file())
            self.assertTrue((installed / "scripts" / "scaffold_skill.py").is_file())
            self.assertTrue((installed / "templates" / "PLATFORMS.md.tmpl").is_file())
            self.assertEqual(list(root.glob(".skill-forge-stage.*")), [])

            result = run([PYTHON, "scripts/install.py", "--target-root", str(root)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            backups = list((Path(tmp) / ".skill-backups").glob("skill-forge.backup.*"))
            self.assertEqual(len(backups), 1)
            self.assertTrue((backups[0] / "SKILL.md").is_file())

            # Installed copies contain runtime files, not the repository's tests/CI.
            result = validate(installed)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_installer_does_not_touch_personal_data_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            personal = home / ".dsh" / "skill-forge"
            personal.mkdir(parents=True)
            profile = personal / "profile.md"
            profile.write_text("private", encoding="utf-8")
            env = os.environ.copy()
            env["HOME"] = str(home)
            env["USERPROFILE"] = str(home)
            env.pop("DSH_SKILLS_DIR", None)
            result = run([PYTHON, "scripts/install.py"], env=env)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertTrue((home / ".dsh" / "skills" / "skill-forge").is_dir())
            self.assertEqual(profile.read_text(encoding="utf-8"), "private")


if __name__ == "__main__":
    unittest.main()
