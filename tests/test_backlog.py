#!/usr/bin/env python3
"""Tests for scripts/backlog.py: slugging, extended header metadata, listing, and next selection.

Copyright: Ben Chatelain. MIT.
"""

from __future__ import annotations

import importlib.util
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "backlog.py"
_spec = importlib.util.spec_from_file_location("backlog", SCRIPT)
assert _spec is not None and _spec.loader is not None
backlog = importlib.util.module_from_spec(_spec)
sys.modules["backlog"] = backlog
_spec.loader.exec_module(backlog)


def _write_decision(root: Path, decision_id: str, status_line: str) -> None:
    path = root / "docs" / "decisions" / f"{decision_id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Title\n\n## Issue\n\nProblem.\n\n## Status\n\n{status_line}\n",
        encoding="utf-8",
    )


def _write_item(root: Path, slug: str, header: str, title: str | None = None) -> Path:
    path = root / "docs" / "backlog" / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    heading = title or slug.replace("-", " ").title()
    header_block = f"\n{header}\n" if header else "\n"
    path.write_text(
        f"# {heading}\n{header_block}\n## Problem\n\nDetails.\n\n## Outcome\n\nDone.\n",
        encoding="utf-8",
    )
    return path


class SlugifyTest(unittest.TestCase):
    def test_kebab_cases_and_strips_punctuation(self) -> None:
        self.assertEqual(
            backlog.slugify("  Add the `doc` command!  "), "add-the-doc-command"
        )

    def test_folds_accents_to_ascii(self) -> None:
        self.assertEqual(backlog.slugify("Café déjà vu"), "cafe-deja-vu")

    def test_rejects_title_without_ascii_alphanumerics(self) -> None:
        with self.assertRaises(ValueError):
            backlog.slugify("日本語")

    def test_rejects_mixed_title_instead_of_dropping_letters(self) -> None:
        for title in ("Bjørn", "Straße"):
            with self.assertRaises(ValueError, msg=title):
                backlog.slugify(title)

    def test_treats_typographic_punctuation_as_separator(self) -> None:
        self.assertEqual(
            backlog.slugify("Don\u2019t drop X \u2014 keep Y\u2026 \U0001f680"),
            "don-t-drop-x-keep-y",
        )

    def test_rejects_multiline_title(self) -> None:
        with self.assertRaises(ValueError):
            backlog.slugify("one\ntwo")


class NewItemTest(unittest.TestCase):
    def test_refuses_to_create_missing_backlog_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                backlog.new_item(Path(tmp), "Fix the thing")
            self.assertFalse((Path(tmp) / "docs").exists())

    def test_writes_skeleton_with_default_priority_and_never_overwrites(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "backlog").mkdir(parents=True)
            path = backlog.new_item(root, "Fix the thing")
            self.assertEqual(path, root / "docs" / "backlog" / "fix-the-thing.md")
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                "# Fix the thing\n\nPriority: Unprioritized\n\n## Problem\n\n## Outcome\n",
            )
            with self.assertRaises(FileExistsError):
                backlog.new_item(root, "Fix the thing")

    def test_writes_priority_and_optional_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "backlog").mkdir(parents=True)
            path = backlog.new_item(root, "Fix the thing", priority="high", size="m")
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                "# Fix the thing\n\nPriority: High\nSize: M\n\n## Problem\n\n## Outcome\n",
            )

    def test_rejects_invalid_priority_or_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "backlog").mkdir(parents=True)
            with self.assertRaises(ValueError):
                backlog.new_item(root, "Bad priority", priority="P0")
            with self.assertRaises(ValueError):
                backlog.new_item(root, "Bad size", priority="High", size="XL")


class SchemaAndSelectionTest(unittest.TestCase):
    def test_reads_groups_sorts_and_summarizes_items(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_decision(
                root,
                "2026-12-25-accepted",
                "This is a proposal that is **accepted**.",
            )
            _write_decision(
                root,
                "2026-12-25-proposed",
                "This is a proposal that is **awaiting review**.",
            )
            _write_item(root, "zeta-low", "Priority: Low")
            _write_item(
                root,
                "alpha-urgent",
                "Priority: Urgent\nSize: S\nDecision: none",
            )
            _write_item(
                root,
                "beta-high",
                "Priority: High\nSize: M\nDecision: [2026-12-25-accepted](../decisions/2026-12-25-accepted.md)",
            )
            _write_item(
                root,
                "gamma-high",
                "Priority: High\nSize: L\nAfter: alpha-urgent,\n  beta-high\nDecision: [2026-12-25-proposed](../decisions/2026-12-25-proposed.md)",
            )
            _write_item(root, "delta-med", "Priority: Medium\nSize: S")

            items = backlog.read_backlog(root)
            self.assertEqual(
                [item.slug for item in items],
                ["alpha-urgent", "beta-high", "gamma-high", "delta-med", "zeta-low"],
            )
            states = {item.slug: item.state for item in items}
            self.assertEqual(
                states,
                {
                    "alpha-urgent": "ready",
                    "beta-high": "ready",
                    "gamma-high": "waits on 2",
                    "delta-med": "needs decision",
                    "zeta-low": None,
                },
            )
            rendered = backlog.render_list(items)
            self.assertIn("Urgent (1)\n  alpha-urgent  [S 1pt ready]", rendered)
            self.assertIn("High (2)\n  beta-high  [M 2pt ready]", rendered)
            self.assertIn("  gamma-high  [L 6pt waits on 2]", rendered)
            self.assertIn(
                "Sized: 4 items, 10 points; ready: 2 items, 3 points", rendered
            )
            self.assertEqual(
                backlog.render_list(items, "Unprioritized"), "Unprioritized (0)"
            )

    def test_flags_cycles_missing_deps_unrecognised_headers_and_unsized_deps(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "a", "Priority: High\nSize: S\nAfter: b\nDecision: none")
            _write_item(root, "b", "Priority: High\nSize: S\nAfter: a\nDecision: none")
            _write_item(root, "c", "Priority: Low\nAfter: a")
            _write_item(root, "d", "Priority: Low\nSzie: S")
            _write_item(root, "e", "")

            items = {item.slug: item for item in backlog.read_backlog(root)}
            self.assertIn(backlog.CYCLE, items["a"].problems)
            self.assertIn(backlog.CYCLE, items["b"].problems)
            self.assertIn("After: needs a Size: line", items["c"].problems)
            self.assertTrue(
                any(p.startswith(backlog.UNRECOGNISED) for p in items["d"].problems)
            )
            self.assertIn("missing Priority: line", items["e"].problems)
            self.assertEqual(items["e"].priority, backlog.INVALID_PRIORITY)

    def test_cli_next_respects_budget_skip_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "big", "Priority: Urgent\nSize: L\nDecision: none")
            _write_item(root, "small", "Priority: High\nSize: S\nDecision: none")

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                rc = backlog.main(["--root", str(root), "next", "2"])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout.getvalue().strip(), "small S 1")

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                rc = backlog.main(["--root", str(root), "next", "6", "big"])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout.getvalue().strip(), "small S 1")

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                rc = backlog.main(["--root", str(root), "next", "0"])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout.getvalue().strip(), "none")

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                rc = backlog.main(["--root", str(root), "next", "6", "nonexistent"])
            self.assertEqual(rc, 1)
            self.assertIn("unknown item nonexistent", stderr.getvalue())

    def test_decision_states_follow_the_linked_records_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_decision(
                root, "d-proposed", "This is a proposal that is **awaiting review**."
            )
            _write_decision(
                root, "d-draft", "This is a **draft**; it is not ready for review."
            )
            _write_decision(root, "d-rejected", "This proposal was **rejected**.")
            _write_decision(root, "d-odd", "Maybe later.")
            for name in ("proposed", "draft", "rejected", "odd"):
                _write_item(
                    root,
                    f"item-{name}",
                    f"Priority: High\nSize: S\nDecision: [d-{name}](../decisions/d-{name}.md)",
                )
            items = {item.slug: item for item in backlog.read_backlog(root)}
            self.assertEqual(items["item-proposed"].state, "decision proposed")
            self.assertEqual(items["item-draft"].state, "decision draft")
            self.assertEqual(items["item-rejected"].state, "decision rejected")
            self.assertIn(
                "Decision: docs/decisions/d-odd.md has no recognised status",
                items["item-odd"].problems,
            )

    def test_flags_malformed_and_missing_decision_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "bad-link", "Priority: High\nSize: S\nDecision: maybe")
            _write_item(
                root,
                "no-file",
                "Priority: High\nSize: S\nDecision: [gone](../decisions/gone.md)",
            )
            items = {item.slug: item for item in backlog.read_backlog(root)}
            self.assertTrue(
                any("neither 'none' nor" in p for p in items["bad-link"].problems)
            )
            self.assertIn(
                "Decision: docs/decisions/gone.md does not exist",
                items["no-file"].problems,
            )
            self.assertTrue(items["bad-link"].state.startswith("invalid:"))

    def test_flags_bad_after_entries_and_sizes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "other", "Priority: Low")
            _write_item(
                root,
                "repeat",
                "Priority: Low\nSize: S\nAfter: other, other\nDecision: none",
            )
            _write_item(
                root, "self", "Priority: Low\nSize: S\nAfter: self\nDecision: none"
            )
            _write_item(
                root,
                "unknown",
                "Priority: Low\nSize: S\nAfter: nope\nDecision: none",
            )
            _write_item(root, "big", "Priority: Low\nSize: XL")
            _write_item(root, "twice", "Priority: Low\nSize: S\nSize: M")
            items = {item.slug: item for item in backlog.read_backlog(root)}
            self.assertIn("After: repeats 'other'", items["repeat"].problems)
            self.assertIn("After: names the item itself", items["self"].problems)
            self.assertIn(
                "After: 'nope' is not an item in docs/backlog/",
                items["unknown"].problems,
            )
            self.assertIn("Size: 'XL' is not S, M or L", items["big"].problems)
            self.assertIn("more than one Size: line", items["twice"].problems)

    def test_cli_list_filters_by_priority_and_rejects_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "hi", "Priority: High\nSize: S\nDecision: none")
            _write_item(root, "lo", "Priority: Low")

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                rc = backlog.main(["--root", str(root), "list", "high"])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout.getvalue().strip(), "High (1)\n  hi  [S 1pt ready]")

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                rc = backlog.main(["--root", str(root), "list", "P0"])
            self.assertEqual(rc, 1)
            self.assertIn("unknown priority", stderr.getvalue())


    def _run(self, root: Path, *argv: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            rc = backlog.main(["--root", str(root), *argv])
        return rc, stdout.getvalue(), stderr.getvalue()

    def test_cli_list_filters_by_priority_and_rejects_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "hi", "Priority: High")
            _write_item(root, "lo", "Priority: Low")

            rc, out, _ = self._run(root, "list", "high")
            self.assertEqual(rc, 0)
            self.assertIn("hi", out)
            self.assertNotIn("lo", out)

            rc, _, err = self._run(root, "list", "bogus")
            self.assertEqual(rc, 1)
            self.assertIn("error:", err)

    def test_cli_new_applies_priority_and_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "backlog").mkdir(parents=True)
            rc, out, err = self._run(root, "new", "Fix the thing", "high", "m")
            self.assertEqual(rc, 0, err)
            path = root / out.strip()
            self.assertEqual(path.name, "fix-the-thing.md")
            text = path.read_text(encoding="utf-8")
            self.assertIn("Priority: High\n", text)
            self.assertIn("Size: M\n", text)

    def test_cli_next_fails_when_any_item_has_problems(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_item(root, "fine", "Priority: High\nSize: S\nDecision: none")
            _write_item(root, "broken", "Size: S")

            rc, out, err = self._run(root, "next", "6")
            self.assertEqual(rc, 1)
            self.assertEqual(out, "")
            self.assertIn("error: broken: missing Priority: line", err)


class RepoBacklogConformanceTest(unittest.TestCase):
    def test_dotfiles_backlog_items_have_valid_headers(self) -> None:
        items = backlog.read_backlog(REPO_ROOT)
        for item in items:
            self.assertEqual(
                item.problems,
                (),
                msg=f"docs/backlog/{item.slug}.md has problems: {item.problems}",
            )
            self.assertNotEqual(item.priority, backlog.INVALID_PRIORITY)


if __name__ == "__main__":
    unittest.main()
