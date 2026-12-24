#!/usr/bin/env python3
"""Tests for scripts/harness_drift.py CLI probe retry behavior."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import harness_drift

OPENCODE_PROBE = {
    "kind": "cli_output_contains",
    "cmd": "opencode",
    "args": "plugin list",
    "pattern": r"\bshared-harness-guard\b",
}


class OpencodePluginListRetryTests(unittest.TestCase):
    def test_retries_once_on_cold_no_plugins_found_and_passes(self) -> None:
        cold = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="No plugins found\n",
            stderr="",
        )
        warm = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="ID VERSION SOURCE\nshared-harness-guard local /tmp/harness.ts\n",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess, "run", side_effect=[cold, warm]
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep") as sleep_mock,
        ):
            res = harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(res["result"], "pass")
        self.assertEqual(run_mock.call_count, 2)
        sleep_mock.assert_called_once_with(harness_drift._OPENCODE_COLD_RETRY_DELAY)

    def test_opencode_gets_the_longer_cli_timeout(self) -> None:
        warm = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="shared-harness-guard local /tmp/harness.ts\n",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess, "run", return_value=warm
            ) as run_mock,
        ):
            harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(run_mock.call_args.kwargs["timeout"], 20)

    def test_fails_when_second_attempt_still_reports_no_plugins_found(self) -> None:
        cold = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="No plugins found\n",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess, "run", side_effect=[cold, cold]
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep") as sleep_mock,
        ):
            res = harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(res["result"], "fail")
        self.assertEqual(run_mock.call_count, 2)
        sleep_mock.assert_called_once()

    def test_second_attempt_timeout_is_unavailable(self) -> None:
        cold = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="No plugins found\n",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess,
                "run",
                side_effect=[cold, subprocess.TimeoutExpired("opencode", 5)],
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep") as sleep_mock,
        ):
            res = harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(res["result"], "unavailable")
        self.assertEqual(run_mock.call_count, 2)
        sleep_mock.assert_called_once()

    def test_second_attempt_oserror_is_unavailable(self) -> None:
        cold = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="No plugins found\n",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess,
                "run",
                side_effect=[cold, OSError("exec failed")],
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep"),
        ):
            res = harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(res["result"], "unavailable")
        self.assertEqual(run_mock.call_count, 2)

    def test_does_not_retry_miss_without_no_plugins_found(self) -> None:
        miss = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess, "run", return_value=miss
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep") as sleep_mock,
        ):
            res = harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(res["result"], "fail")
        self.assertEqual(run_mock.call_count, 1)
        sleep_mock.assert_not_called()

    def test_does_not_retry_when_first_attempt_matches(self) -> None:
        warm = subprocess.CompletedProcess(
            args=["opencode", "plugin", "list"],
            returncode=0,
            stdout="shared-harness-guard local /tmp/harness.ts\n",
            stderr="",
        )
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/opencode"
            ),
            mock.patch.object(
                harness_drift.subprocess, "run", return_value=warm
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep") as sleep_mock,
        ):
            res = harness_drift.run_probe("opencode", OPENCODE_PROBE, home=Path("/tmp"))

        self.assertEqual(res["result"], "pass")
        self.assertEqual(run_mock.call_count, 1)
        sleep_mock.assert_not_called()

    def test_does_not_retry_other_harnesses(self) -> None:
        miss = subprocess.CompletedProcess(
            args=["claude", "plugin", "list"],
            returncode=0,
            stdout="No plugins found\n",
            stderr="",
        )
        probe = {
            "kind": "cli_output_contains",
            "cmd": "claude",
            "args": "plugin list",
            "pattern": r"\bfoo\b",
        }
        with (
            mock.patch.object(
                harness_drift, "resolve_cli", return_value="/usr/bin/claude"
            ),
            mock.patch.object(
                harness_drift.shutil, "which", return_value="/usr/bin/claude"
            ),
            mock.patch.object(
                harness_drift.subprocess, "run", return_value=miss
            ) as run_mock,
            mock.patch.object(harness_drift.time, "sleep") as sleep_mock,
        ):
            res = harness_drift.run_probe("claude", probe, home=Path("/tmp"))

        self.assertEqual(res["result"], "fail")
        self.assertEqual(run_mock.call_count, 1)
        sleep_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
