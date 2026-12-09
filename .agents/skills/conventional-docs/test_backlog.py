import tempfile
import unittest
from pathlib import Path

import backlog


class SlugifyTest(unittest.TestCase):
    def test_kebab_cases_and_strips_punctuation(self):
        self.assertEqual(backlog.slugify("  Add the `doc` command!  "), "add-the-doc-command")

    def test_folds_accents_to_ascii(self):
        self.assertEqual(backlog.slugify("Café déjà vu"), "cafe-deja-vu")

    def test_rejects_title_without_ascii_alphanumerics(self):
        with self.assertRaises(ValueError):
            backlog.slugify("日本語")

    def test_rejects_mixed_title_instead_of_dropping_letters(self):
        for title in ("Bjørn", "Straße"):
            with self.assertRaises(ValueError, msg=title):
                backlog.slugify(title)

    def test_rejects_multiline_title(self):
        with self.assertRaises(ValueError):
            backlog.slugify("one\ntwo")


class NewItemTest(unittest.TestCase):
    def test_refuses_to_create_missing_backlog_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                backlog.new_item(Path(tmp), "Fix the thing")
            self.assertFalse((Path(tmp) / "docs").exists())

    def test_writes_exact_skeleton_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "backlog").mkdir(parents=True)
            path = backlog.new_item(root, "Fix the thing")
            self.assertEqual(path, root / "docs" / "backlog" / "fix-the-thing.md")
            self.assertEqual(path.read_text(), "# Fix the thing\n\n## Problem\n\n## Outcome\n")
            with self.assertRaises(FileExistsError):
                backlog.new_item(root, "Fix the thing")

    def test_list_returns_sorted_slugs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "backlog").mkdir(parents=True)
            backlog.new_item(root, "Beta")
            backlog.new_item(root, "Alpha")
            self.assertEqual(backlog.list_items(root), ["alpha", "beta"])


if __name__ == "__main__":
    unittest.main()
