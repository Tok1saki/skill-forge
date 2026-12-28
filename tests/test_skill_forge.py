#!/usr/bin/env python3
"""Tests for the skill-forge repository, validator, scaffold and installer."""

from __future__ import annotations

import re
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
    )


def copy_repo(destination: Path) -> Path:
    target = destination / "skill-forge"
    shutil.copytree(REPO_ROOT, target)
    return target


class SkillForgeTests(unittest.TestCase):
    def test_repository_validates_as_standard_repo(self) -> None:
        result = run(["bash", "scripts/validate.sh", "--standard-repo"])
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("校验通过", result.stdout)

    def test_validator_rejects_missing_skill_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            (repo / "SKILL.md").unlink()
            result = run(["bash", "scripts/validate.sh", "--root", str(repo)])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SKILL.md", result.stderr)

    def test_validator_rejects_todo_left_in_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            skill = repo / "SKILL.md"
            skill.write_text(skill.read_text(encoding="utf-8") + "\n<!-- TODO: fill me -->\n", encoding="utf-8")
            result = run(["bash", "scripts/validate.sh", "--root", str(repo)])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("占位符", result.stderr)

    def test_explicit_only_check_rejects_auto_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            skill = repo / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            text = re.sub(
                r"(?m)^disable-model-invocation:.*$",
                "disable-model-invocation: false",
                text,
                count=1,
            )
            skill.write_text(text, encoding="utf-8")
            result = run(["bash", "scripts/validate.sh", "--root", str(repo), "--explicit-only"])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("disable-model-invocation: true", result.stderr)

    def test_scaffold_creates_valid_explicit_skill_after_filling_todos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-skill"
            result = run(
                [
                    "python3",
                    "scripts/scaffold_skill.py",
                    "--name",
                    "sample-skill",
                    "--description",
                    "Sample skill used by the scaffold tests. Only explicit invocation is allowed.",
                    "--target",
                    str(target),
                    "--author",
                    "Test Author",
                    "--date",
                    "2026-01-02",
                ]
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            skill_text = (target / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: true", skill_text)
            self.assertIn("/sample-skill", skill_text)
            self.assertNotIn("{{", skill_text)
            self.assertIn("<!-- TODO", skill_text)

            # The unfinished skeleton must be rejected.
            result = run(["bash", "scripts/validate.sh", "--root", str(target), "--standard-repo"])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("占位符", result.stderr)

            # Fill the only deliberately unfinished part of the sample.
            filled = re.sub(r"<!-- TODO[^\n]*-->\n?", "", skill_text)
            (target / "SKILL.md").write_text(filled, encoding="utf-8")
            result = run(["bash", "scripts/validate.sh", "--root", str(target), "--standard-repo", "--explicit-only"])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertNotIn("{{", filled)
            self.assertIn("2026", (target / "LICENSE").read_text(encoding="utf-8"))

    def test_scaffold_supports_auto_mode_only_when_requested(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "auto-skill"
            result = run(
                [
                    "python3",
                    "scripts/scaffold_skill.py",
                    "--name",
                    "auto-skill",
                    "--description",
                    "Auto-triggered sample skill for testing the allow-auto scaffold option.",
                    "--target",
                    str(target),
                    "--allow-auto",
                ]
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            skill = target / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: false", text)
            self.assertNotIn("{{", text)
            skill.write_text(re.sub(r"<!-- TODO[^\n]*-->\n?", "", text), encoding="utf-8")
            result = run(["bash", "scripts/validate.sh", "--root", str(target), "--standard-repo"])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_scaffold_rejects_non_empty_and_mismatched_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-skill"
            target.mkdir()
            (target / "keep.txt").write_text("do not overwrite", encoding="utf-8")
            result = run(
                [
                    "python3",
                    "scripts/scaffold_skill.py",
                    "--name",
                    "sample-skill",
                    "--description",
                    "A description long enough for the test.",
                    "--target",
                    str(target),
                ]
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("拒绝覆盖", result.stderr)
            self.assertTrue((target / "keep.txt").exists())

            other = Path(tmp) / "wrong-name"
            result = run(
                [
                    "python3",
                    "scripts/scaffold_skill.py",
                    "--name",
                    "sample-skill",
                    "--description",
                    "A description long enough for the test.",
                    "--target",
                    str(other),
                ]
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("必须与 skill 名称", result.stderr)

    def test_installer_into_temporary_root_and_reinstall_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            result = run(["bash", "scripts/install.sh", "--target-root", str(root)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            installed = root / "skill-forge"
            self.assertTrue((installed / "SKILL.md").is_file())
            self.assertTrue((installed / "scripts" / "validate_skill.py").is_file())
            self.assertFalse((root / ".skill-forge-stage").exists())

            result = run(["bash", "scripts/install.sh", "--target-root", str(root)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            backups = list((Path(tmp) / ".skill-backups").glob("skill-forge.backup.*"))
            self.assertEqual(len(backups), 1)
            self.assertTrue((backups[0] / "SKILL.md").is_file())

            result = run(["bash", "scripts/validate.sh", "--root", str(installed)])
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
            env.pop("DSH_SKILLS_DIR", None)
            result = subprocess.run(
                ["bash", "scripts/install.sh"],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertTrue((home / ".dsh" / "skills" / "skill-forge").is_dir())
            self.assertEqual(profile.read_text(encoding="utf-8"), "private")


if __name__ == "__main__":
    unittest.main()
