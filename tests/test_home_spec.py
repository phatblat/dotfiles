#!/usr/bin/env python3
"""Tests for scripts/home_spec.py: file-linked skill directory-symlink guard and link migration.

Copyright: Ben Chatelain. MIT.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "home_spec.py"
_spec = importlib.util.spec_from_file_location("home_spec", SCRIPT)
assert _spec is not None and _spec.loader is not None
home_spec = importlib.util.module_from_spec(_spec)
sys.modules["home_spec"] = home_spec
_spec.loader.exec_module(home_spec)


def _init_repo(root: Path, files: dict[str, str]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)


class EnsureLinksClaudeSkillsGuardTest(unittest.TestCase):
    def test_unlinks_external_directory_symlink_without_touching_external_repo(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "dotfiles"
            external = base / "agents-skills" / "skills" / "authoring-skills"
            fake_home = base / "home"

            _init_repo(
                repo,
                {
                    ".claude/skills/authoring-skills/SKILL.md": "<!-- pointer -->\n",
                    ".claude/skills/dangling-skill/SKILL.md": "<!-- pointer -->\n",
                    ".claude/skills/real-dir/SKILL.md": "<!-- pointer -->\n",
                },
            )
            external.mkdir(parents=True)
            upstream_skill = external / "SKILL.md"
            upstream_ref = external / "references" / "guide.md"
            upstream_ref.parent.mkdir(parents=True)
            upstream_skill.write_text("# Upstream authoring-skills\n")
            upstream_ref.write_text("# Upstream guide\n")

            claude_skills = fake_home / ".claude" / "skills"
            claude_skills.mkdir(parents=True)
            # Legacy directory symlink pointing into external git repo
            (claude_skills / "authoring-skills").symlink_to(external)
            # Broken/dangling directory symlink for a managed skill
            (claude_skills / "dangling-skill").symlink_to(base / "missing-target")
            # Real directory already holding a file-level SKILL.md symlink
            real_dir = claude_skills / "real-dir"
            real_dir.mkdir()
            (real_dir / "SKILL.md").symlink_to(
                repo / ".claude" / "skills" / "real-dir" / "SKILL.md"
            )
            # Unmanaged user directory symlink not present in dotfiles deploy spec
            unmanaged_target = base / "custom-skill"
            unmanaged_target.mkdir()
            (claude_skills / "unmanaged-skill").symlink_to(unmanaged_target)

            with mock.patch.dict(os.environ, {"HOME": str(fake_home)}):
                rc = home_spec.ensure_links(repo)

            self.assertEqual(rc, 0)
            self.assertFalse(os.path.lexists(claude_skills / "authoring-skills"))
            self.assertFalse(os.path.lexists(claude_skills / "dangling-skill"))
            # External repository contents remain completely untouched
            self.assertEqual(
                upstream_skill.read_text(), "# Upstream authoring-skills\n"
            )
            self.assertEqual(upstream_ref.read_text(), "# Upstream guide\n")
            # Real managed directory and unmanaged user symlink are preserved
            self.assertTrue(real_dir.is_dir())
            self.assertFalse(real_dir.is_symlink())
            self.assertTrue((real_dir / "SKILL.md").is_symlink())
            self.assertTrue((claude_skills / "unmanaged-skill").is_symlink())

    def test_file_link_dirs_lists_only_tracked_claude_skill_subdirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "dotfiles"
            _init_repo(
                repo,
                {
                    ".claude/skills/alpha/SKILL.md": "a\n",
                    ".claude/skills/beta/SKILL.md": "b\n",
                    ".claude/skills/README.md": "top-level file\n",
                    ".agents/skills/alpha/SKILL.md": "shared\n",
                },
            )
            self.assertEqual(
                home_spec.file_link_dirs(repo),
                [".claude/skills/alpha", ".claude/skills/beta"],
            )
            # .claude/skills entries remain file-level links in render(), not collapsed
            rendered = home_spec.render(repo)
            self.assertIn('[dotfiles."~/.claude/skills/alpha/SKILL.md"]', rendered)
            self.assertNotIn('[dotfiles."~/.claude/skills/alpha"]', rendered)
            self.assertIn('[dotfiles."~/.agents/skills/alpha"]', rendered)


class BranchScopedDocsTest(unittest.TestCase):
    def test_render_excludes_plan_and_todo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "dotfiles"
            _init_repo(
                repo,
                {"PLAN.md": "plan\n", "TODO.md": "todo\n", ".config/keep": "x\n"},
            )
            rendered = home_spec.render(repo)
            self.assertNotIn("PLAN.md", rendered)
            self.assertNotIn("TODO.md", rendered)
            self.assertIn("~/.config/keep", rendered)


if __name__ == "__main__":
    unittest.main()
