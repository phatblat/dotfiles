"""Unit tests for the scripted OMP review-wave workflow."""

from __future__ import annotations

import importlib.util
import json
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

    def test_prompts_tell_subagents_to_use_cwd_and_never_cd(self) -> None:
        prompts = (
            review_wave.build_tester_prompt(repo_root="/repo", base_sha="abc123"),
            review_wave.build_reviewer_prompt(
                repo_root="/repo", base_sha="abc123", task_headings=("Task 1",)
            ),
            review_wave.build_security_prompt(
                repo_root="/repo",
                base_sha="abc123",
                changed_files=("scripts/foo.py",),
                deleted_files=(),
            ),
        )
        for prompt in prompts:
            self.assertIn("never cd", prompt)
            self.assertIn("cwd", prompt)

    def test_security_schema_allows_bundled_extra_properties(self) -> None:
        self.assertNotIn("additionalProperties", review_wave.SECURITY_SCHEMA)
        finding_schema = review_wave.SECURITY_SCHEMA["properties"]["findings"]["items"]
        self.assertNotIn("additionalProperties", finding_schema)
        loc_schema = finding_schema["properties"]["locations"]["items"]
        self.assertNotIn("additionalProperties", loc_schema)


class NormalizationTests(unittest.TestCase):
    def test_security_severity_mapping_and_sorting(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={
                "commands_run": ["just test"],
                "passed": True,
                "failures": [],
            },
            reviewer_result={
                "verdict": "approve",
                "findings": [
                    {
                        "severity": "minor",
                        "path": "b.py",
                        "line": 10.0,
                        "issue": "rename local",
                        "fix": "use descriptive name",
                    }
                ],
            },
            security_result={
                "coverage_summary": "checked all files",
                "findings": [
                    {
                        "severity": "critical",
                        "title": "RCE",
                        "summary": "shell eval",
                        "remediation": "remove eval",
                        "locations": [{"path": "0.py", "start_line": 7}],
                    },
                    {
                        "severity": "high",
                        "title": "Command injection",
                        "summary": "unsanitized argv",
                        "remediation": "use execFile",
                        "locations": [{"path": "a.py", "start_line": 42}],
                    },
                    {
                        "severity": "low",
                        "title": "Verbose error",
                        "summary": "prints stack",
                        "locations": [{"path": "c.py", "start_line": True}],
                    },
                    {
                        "severity": "informational",
                        "title": "Note",
                        "summary": "minor observation",
                        "locations": [{"path": "d.py", "start_line": 1}],
                    },
                ],
            },
        )

        self.assertEqual(report["verdict"], "changes_requested")
        self.assertEqual(len(report["blockers"]), 2)
        self.assertEqual(
            [(b["path"], b["line"]) for b in report["blockers"]],
            [("0.py", 7), ("a.py", 42)],
        )
        self.assertEqual(
            [item["severity"] for item in report["findings"]],
            ["blocker", "blocker", "minor", "minor", "nit"],
        )
        # Float 10.0 -> int 10; bool True -> default 0.
        lines_by_path = {item["path"]: item["line"] for item in report["findings"]}
        self.assertEqual(lines_by_path["b.py"], 10)
        self.assertEqual(lines_by_path["c.py"], 0)

    def test_delivery_reviewer_blocker_requests_changes(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={"commands_run": [], "passed": True, "failures": []},
            reviewer_result={
                "verdict": "changes_requested",
                "findings": [
                    {
                        "severity": "blocker",
                        "path": "x.py",
                        "line": 3,
                        "issue": "broken invariant",
                        "fix": "enforce check",
                    }
                ],
            },
            security_result={"findings": []},
        )
        self.assertEqual(report["verdict"], "changes_requested")
        self.assertEqual(len(report["blockers"]), 1)
        self.assertEqual(report["blockers"][0]["source"], "delivery-reviewer")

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
            tester_result={
                "commands_run": ["just lint"],
                "passed": True,
                "failures": [],
            },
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

    def test_malformed_or_rejecting_reviewer_never_silently_approves(self) -> None:
        missing_findings = review_wave.aggregate_review_wave(
            tester_result={"commands_run": [], "passed": True, "failures": []},
            reviewer_result={"verdict": "approve"},
            security_result={"findings": []},
        )
        self.assertEqual(missing_findings["verdict"], "degraded")
        self.assertEqual(missing_findings["errors"][0]["branch"], "delivery-reviewer")

        rejected_no_blockers = review_wave.aggregate_review_wave(
            tester_result={"commands_run": [], "passed": True, "failures": []},
            reviewer_result={"verdict": "changes_requested", "findings": []},
            security_result={"findings": []},
        )
        self.assertEqual(rejected_no_blockers["verdict"], "changes_requested")

    def test_coerce_error_envelope_non_dict_and_missing_passed(self) -> None:
        report = review_wave.aggregate_review_wave(
            tester_result={"commands_run": []},
            reviewer_result={"error": "yielded error envelope"},
            security_result="not-a-dict",
        )
        self.assertEqual(report["verdict"], "degraded")
        branches = {entry["branch"] for entry in report["errors"]}
        self.assertEqual(
            branches, {"delivery-tester", "delivery-reviewer", "security-reviewer"}
        )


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
            handles: list[Any],
            *,
            timeout: float | None = None,
            raise_errors: bool = True,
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

    def test_timeout_and_json_decode_errors_preserve_completed_siblings(self) -> None:
        def fake_agent(prompt: str, **kwargs: Any) -> str:
            return kwargs["agent"]

        def fake_wait(
            handles: list[Any],
            *,
            timeout: float | None = None,
            raise_errors: bool = True,
        ) -> list[Any]:
            if len(handles) == 3:
                raise TimeoutError("agent handle reviewer is still running")
            target = handles[0]
            if target == "delivery-tester":
                return [{"commands_run": ["just lint"], "passed": True, "failures": []}]
            if target == "delivery-reviewer":
                raise TimeoutError("delivery-reviewer still running")
            raise json.JSONDecodeError("Expecting value", "not json", 0)

        report = review_wave.run_review_wave(
            base_sha="deadbeef",
            changed_files=("a.py",),
            timeout=30,
            spawn_agent=fake_agent,
            wait_handles=fake_wait,
        )

        self.assertEqual(report["verdict"], "degraded")
        self.assertTrue(report["passed_checks"])
        self.assertEqual(report["commands_run"], ["just lint"])
        self.assertEqual(
            [err["branch"] for err in report["errors"]],
            ["delivery-reviewer", "security-reviewer"],
        )

    def test_resolves_eval_helpers_from_caller_globals(self) -> None:
        def fake_agent(prompt: str, **kwargs: Any) -> str:
            return kwargs["agent"]

        def fake_wait(
            handles: list[Any],
            *,
            timeout: float | None = None,
            raise_errors: bool = True,
        ) -> list[Any]:
            return [
                {"commands_run": [], "passed": True, "failures": []},
                {"verdict": "approve", "findings": []},
                {"findings": []},
            ]

        ns = globals()
        ns["agent"] = fake_agent
        ns["wait"] = fake_wait
        try:
            report = review_wave.run_review_wave("deadbeef", ("a.py",))
        finally:
            ns.pop("agent", None)
            ns.pop("wait", None)
        self.assertEqual(report["verdict"], "approve")

    def test_wait_length_mismatch_raises(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "returned 2 results for 3"):
            review_wave.run_review_wave(
                "deadbeef",
                ("a.py",),
                spawn_agent=lambda prompt, **kw: kw["agent"],
                wait_handles=lambda hs, **kw: [{}, {}],
            )

    def test_missing_eval_helpers_raises_clear_error(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "OMP eval prelude helper 'agent'"):
            review_wave.run_review_wave("deadbeef", ("a.py",))


if __name__ == "__main__":
    unittest.main()
