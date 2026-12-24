#!/usr/bin/env python3
"""bash_rules() renders the [approval] tables of .config/ness/policy.toml."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import harness_policy

BASELINE = Path(__file__).resolve().parent / "fixtures" / "harness_policy_bash_rules.json"


class BashRulesTests(unittest.TestCase):
    def test_reads_approval_from_policy_toml(self) -> None:
        approval = harness_policy.load_approval()
        self.assertIn("rm", approval["prompt_prefix"])
        self.assertIn("sudo", approval["deny_prefix"])

    def test_matches_pre_change_snapshot(self) -> None:
        before = json.loads(BASELINE.read_text())
        for style in ("claude-deny", "opencode", "omp"):
            self.assertEqual(harness_policy.bash_rules(style), before[style], style)
        self.assertEqual(harness_policy.bash_rules("claude"), before["claude"]["rules"])
        self.assertEqual(harness_policy.OMP_APPROVAL_MODE, before["modes"]["omp_approval_mode"])

    def test_opencode_excludes_arbitrary_file_readers_and_empty_mcp_servers(self) -> None:
        opencode_rules = harness_policy.bash_rules("opencode")
        for reader in (
            "cat",
            "head",
            "tail",
            "nl",
            "jq",
            "yq",
            "sed",
            "awk",
            "cut",
            "diff",
            "sort",
            "uniq",
            "grep",
            "rg",
            "sg",
            "python3",
            "tr",
            "tee",
            "cmp",
            "prettier",
            "printenv",
            "shfmt",
            "timeout",
            "xargs",
            "env",
        ):
            self.assertNotIn(f"{reader}*", opencode_rules)
            self.assertNotIn(reader, opencode_rules)
        self.assertEqual(harness_policy.MCP_SERVERS, {})

    def test_antigravity_style_removed(self) -> None:
        with self.assertRaises(ValueError):
            harness_policy.bash_rules("antigravity")


if __name__ == "__main__":
    unittest.main()
