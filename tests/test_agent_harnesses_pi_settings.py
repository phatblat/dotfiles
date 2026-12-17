#!/usr/bin/env python3
"""Tests for Pi settings rendering and the lastChangelogVersion tolerance."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "agent-harnesses.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_module() -> Any:
    spec = importlib.util.spec_from_file_location("agent_harnesses_pi_settings", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RenderPiSettingsTests(unittest.TestCase):
    mod: Any

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def _render(self, existing: dict[str, Any] | None) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            pi_agent = Path(tmp)
            if existing is not None:
                (pi_agent / "settings.json").write_text(json.dumps(existing))
            with mock.patch.object(self.mod, "PI_AGENT", pi_agent):
                return self.mod.render_pi_settings()

    def test_strips_changelog_version_and_keeps_user_keys(self) -> None:
        rendered = self._render(
            {"lastChangelogVersion": "0.9.1", "defaultModel": "my-model", "theme": "dark"}
        )
        data = json.loads(rendered)
        self.assertNotIn("lastChangelogVersion", data)
        self.assertEqual(data["defaultModel"], "my-model")
        self.assertEqual(data["theme"], "dark")

    def test_output_is_sorted_with_trailing_newline(self) -> None:
        rendered = self._render(None)
        self.assertTrue(rendered.endswith("}\n"))
        self.assertEqual(rendered, json.dumps(json.loads(rendered), indent=2, sort_keys=True) + "\n")


class MatchesIgnoringChangelogTests(unittest.TestCase):
    mod: Any

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def matches(self, current: str, expected: str) -> bool:
        return self.mod._pi_settings_matches_ignoring_changelog(current, expected)

    def test_ignores_changelog_key_order_and_missing_newline(self) -> None:
        expected = '{\n  "a": 1,\n  "b": 2\n}\n'
        current = '{"b":2,"lastChangelogVersion":"0.9.1","a":1}'
        self.assertTrue(self.matches(current, expected))

    def test_rejects_a_real_difference(self) -> None:
        expected = '{"a": 1}\n'
        self.assertFalse(self.matches('{"a": 2, "lastChangelogVersion": "x"}', expected))

    def test_rejects_invalid_json_and_non_objects(self) -> None:
        self.assertFalse(self.matches("{not json", '{"a": 1}'))
        self.assertFalse(self.matches("[1]", '{"a": 1}'))
        self.assertFalse(self.matches('{"a": 1}', "[1]"))


if __name__ == "__main__":
    unittest.main()
