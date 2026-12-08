"""Unit tests for the scripted OMP review-wave workflow."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = (
    REPO_ROOT
    / ".omp"
    / "agent"
    / "teams"
    / "feature-delivery"
    / "workflows"
    / "review_wave.py"
)


def _load_module() -> Any:
    spec = importlib.util.spec_from_file_location("omp_review_wave", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review_wave = _load_module()


class PromptContractTests(unittest.TestCase):
    def test_prompts_embed_subagent_output_schema_contract(self) -> None:
        tester_prompt = review_wave.build_tester_prompt(
            repo_root="/repo", base_sha="abc123"
        )
        reviewer_prompt = review_wave.build_reviewer_prompt(
            repo_root="/repo", base_sha="abc123", task_headings=("Task 1: add wave",)
        )
        security_prompt = review_wave.build_security_prompt(
            repo_root="/repo",
            base_sha="abc123",
            changed_files=("scripts/foo.py",),
            deleted_files=("scripts/old.py",),
        )

        for prompt in (tester_prompt, reviewer_prompt, security_prompt):
            self.assertIn('{"data": {...}}', prompt)
            self.assertIn('{"error": "<message>"}', prompt)
            self.assertIn('Do not wrap the object in an extra "result" key.', prompt)

        self.assertIn("commands_run, passed, failures", tester_prompt)
        self.assertIn("verdict, findings", reviewer_prompt)
        self.assertIn("Task 1: add wave", reviewer_prompt)
        self.assertIn("scripts/foo.py", security_prompt)
        self.assertIn("scripts/old.py", security_prompt)


class NormalizationTests(unittest.TestCase):
    def test_security_severity_mapping_and_sorting(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={"commands_run": ["just test"], "passed": True, "failures": []},
            reviewer_result={
                "verdict": "approve",
                "findings": [
                    {
                        "severity": "minor",
                        "path": "b.py",
                        "line": 10,
                        "issue": "rename local",
                        "fix": "use descriptive name",
                    }
                ],
            },
            security_result={
                "findings": [
                    {
                        "severity": "high",
                        "title": "Command injection",
                        "summary": "unsanitized argv",
                        "remediation": "use execFile",
                        "locations": [{"path": "a.py", "start_line": 42}],
                    },
                    {
                        "severity": "informational",
                        "title": "Note",
                        "summary": "minor observation",
                        "locations": [{"path": "c.py", "start_line": 1}],
                    },
                ]
            },
        )

        self.assertEqual(report["verdict"], "changes_requested")
        self.assertEqual(len(report["blockers"]), 1)
        self.assertEqual(report["blockers"][0]["source"], "security-reviewer")
        self.assertEqual(report["blockers"][0]["path"], "a.py")
        self.assertEqual(report["blockers"][0]["line"], 42)
        self.assertEqual(report["blockers"][0]["fix"], "use execFile")
        self.assertEqual(
            [item["severity"] for item in report["findings"]],
            ["blocker", "minor", "nit"],
        )

    def test_malformed_findings_are_never_dropped(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={"commands_run": [], "passed": True, "failures": []},
            reviewer_result={
                "verdict": "approve",
                "findings": [{"severity": "unknown-level"}],
            },
            security_result={
                "findings": [
                    "unstructured warning",
                    {"severity": "mystery", "locations": []},
                ]
            },
        )

        self.assertEqual(report["verdict"], "approve")
        self.assertEqual(len(report["findings"]), 3)
        for item in report["findings"]:
            self.assertEqual(item["severity"], "major")
            self.assertEqual(item["path"], "unknown")
            self.assertEqual(item["line"], 0)
            self.assertTrue(item["issue"])


class FailureIsolationTests(unittest.TestCase):
    def test_single_branch_failure_degrades_without_dropping_siblings(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={"commands_run": ["just lint"], "passed": True, "failures": []},
            reviewer_result=RuntimeError("reviewer timed out"),
            security_result={
                "findings": [
                    {
                        "severity": "medium",
                        "title": "Weak default",
                        "summary": "defaults open",
                        "locations": [{"path": "cfg.toml", "start_line": 5}],
                    }
                ]
            },
        )

        self.assertEqual(report["verdict"], "degraded")
        self.assertTrue(report["passed_checks"])
        self.assertEqual(len(report["findings"]), 1)
        self.assertEqual(report["findings"][0]["severity"], "major")
        self.assertEqual(
            report["errors"],
            [{"branch": "delivery-reviewer", "error": "reviewer timed out"}],
        )

    def test_blocker_still_requests_changes_even_when_sibling_errors(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={
                "commands_run": ["just test"],
                "passed": False,
                "failures": [{"command": "just test", "excerpt": "FAIL test_x"}],
            },
            reviewer_result={"verdict": "approve", "findings": []},
            security_result=RuntimeError("security branch cancelled"),
        )

        self.assertEqual(report["verdict"], "changes_requested")
        self.assertFalse(report["passed_checks"])
        self.assertEqual(len(report["check_failures"]), 1)
        self.assertEqual(len(report["errors"]), 1)


class RunReviewWaveTests(unittest.TestCase):
    def test_wave_spawns_three_specialists_and_waits_with_raise_errors_false(
        self,
    ) -> None:
        spawned: list[dict[str, Any]] = []
        wait_calls: list[dict[str, Any]] = []

        def fake_agent(prompt: str, **kwargs: Any) -> dict[str, Any]:
            call = {"prompt": prompt, **kwargs}
            spawned.append(call)
            return {"handle": kwargs["agent"]}

        def fake_wait(
            handles: list[Any], *, timeout: float | None = None, raise_errors: bool = True
        ) -> list[Any]:
            wait_calls.append(
                {
                    "handles": handles,
                    "timeout": timeout,
                    "raise_errors": raise_errors,
                }
            )
            return [
                {"commands_run": ["just lint"], "passed": True, "failures": []},
                {"verdict": "approve", "findings": []},
                {"findings": []},
            ]

        report = review_wave.run_review_wave(
            base_sha="deadbeef",
            changed_files=("scripts/example.py",),
            deleted_files=("scripts/removed.py",),
            repo_root="/repo",
            timeout=120,
            spawn_agent=fake_agent,
            wait_handles=fake_wait,
        )

        self.assertEqual(report["verdict"], "approve")
        self.assertEqual(
            [call["agent"] for call in spawned],
            ["delivery-tester", "delivery-reviewer", "security-reviewer"],
        )
        for call in spawned:
            self.assertEqual(call["schema_mode"], "permissive")
            self.assertIsInstance(call["schema"], dict)
        self.assertEqual(len(wait_calls), 1)
        self.assertFalse(wait_calls[0]["raise_errors"])
        self.assertEqual(wait_calls[0]["timeout"], 120)

    def test_missing_eval_helpers_raises_clear_error(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "OMP eval prelude helper 'agent'"):
            review_wave.run_review_wave("deadbeef", ("a.py",))


if __name__ == "__main__":
    unittest.main()
