#!/usr/bin/env python3
"""Tests for harness-sessions: usage confidence labels, Pi session roots, OMP error classes."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("harness_sessions", SCRIPTS / "harness-sessions.py")
assert spec is not None and spec.loader is not None
hs = importlib.util.module_from_spec(spec)
sys.modules["harness_sessions"] = hs
spec.loader.exec_module(hs)


def _obs(kind: str, name: str, ok: bool | None) -> object:
    sink: list = []
    hs.emit(sink, harness="omp", session="s1", kind=kind, name=name, ok=ok)
    return sink[0]


def _confidence(kind: str, name: str, ok: bool | None) -> str:
    return hs.aggregate_usage([_obs(kind, name, ok)])[0]["confidence"]


class UsageConfidenceTests(unittest.TestCase):
    def test_unjoined_device_and_skill_attempts_are_not_confirmed(self) -> None:
        self.assertEqual(_confidence("device_call", "ast_grep", None), "attempt only")
        self.assertEqual(_confidence("skill_read", "brainstorm", None), "attempt only")

    def test_a_joined_result_confirms_the_call_even_when_it_failed(self) -> None:
        self.assertEqual(_confidence("tool_call", "write", False), "confirmed invocation")
        self.assertEqual(_confidence("tool_call", "write", True), "confirmed invocation")

    def test_events_without_a_result_stay_confirmed(self) -> None:
        self.assertEqual(_confidence("skill_invoke", "brainstorm", None), "confirmed invocation")


class PiSessionRootTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        patcher = mock.patch.object(hs, "HOME", self.home)
        patcher.start()
        self.addCleanup(patcher.stop)
        env = {k: v for k, v in os.environ.items() if not k.startswith("PI_")}
        env_patcher = mock.patch.dict(os.environ, env, clear=True)
        env_patcher.start()
        self.addCleanup(env_patcher.stop)

    def _store(self) -> object:
        return hs.SESSION_STORES["pi"]

    def test_session_dir_env_beats_settings_and_agent_dir(self) -> None:
        agent = self.home / "agent"
        agent.mkdir()
        (agent / "settings.json").write_text(json.dumps({"sessionDir": str(self.home / "from-settings")}))
        flat = self.home / "pi-sessions-flat"
        with mock.patch.dict(
            os.environ,
            {"PI_CODING_AGENT_DIR": str(agent), "PI_CODING_AGENT_SESSION_DIR": str(flat)},
        ):
            root, source = hs.resolve_session_root("pi", self._store())
        self.assertEqual((root, source), (flat, "env:PI_CODING_AGENT_SESSION_DIR"))

    def test_settings_session_dir_beats_agent_dir(self) -> None:
        agent = self.home / "agent"
        agent.mkdir()
        custom = self.home / "custom-transcripts"
        (agent / "settings.json").write_text(json.dumps({"sessionDir": str(custom)}))
        with mock.patch.dict(os.environ, {"PI_CODING_AGENT_DIR": str(agent)}):
            root, source = hs.resolve_session_root("pi", self._store())
        self.assertEqual((root, source), (custom, "settings:sessionDir"))

    def test_custom_session_dir_is_scanned_whatever_its_basename(self) -> None:
        flat = self.home / "pi-sessions-flat"
        flat.mkdir()
        (flat / "2026-10-18T00-00-00_abc.jsonl").write_text(
            json.dumps({"type": "session", "id": "abc", "timestamp": "2026-10-18T00:00:00Z"}) + "\n"
        )
        with mock.patch.dict(os.environ, {"PI_CODING_AGENT_SESSION_DIR": str(flat)}):
            _, coverage = hs.scan_harness("pi", since_days=365, max_files=10)
        self.assertEqual(coverage.files_seen, 1)

    def test_files_dropped_by_max_files_are_reported_as_a_gap(self) -> None:
        flat = self.home / "pi-sessions-flat"
        flat.mkdir()
        for sid in ("a", "b", "c"):
            (flat / f"2026-10-18T00-00-00_{sid}.jsonl").write_text(
                json.dumps({"type": "session", "id": sid, "timestamp": "2026-10-18T00:00:00Z"}) + "\n"
            )
        with mock.patch.dict(os.environ, {"PI_CODING_AGENT_SESSION_DIR": str(flat)}):
            _, coverage = hs.scan_harness("pi", since_days=365, max_files=2)
        self.assertEqual(coverage.files_skipped_max, 1)
        self.assertTrue(any("--max-files 2 skipped 1 of 3" in gap for gap in coverage.gaps))


class OmpErrorClassTests(unittest.TestCase):
    def test_a_blank_leading_line_does_not_hide_the_message(self) -> None:
        message = {"content": "\n\nprotected file blocked: /Users/x/.ssh/id_ed25519"}
        self.assertEqual(hs._omp_error_class(message), "guard")

    def test_the_last_line_classifies_when_the_first_matches_nothing(self) -> None:
        message = {"content": [{"type": "text", "text": "build output\nmore output\n\nCommand exited with code 1"}]}
        self.assertEqual(hs._omp_error_class(message), "exit_code")

    def test_the_first_line_wins_over_the_last(self) -> None:
        message = {"content": "protected file blocked: /x/.env\nCommand exited with code 1"}
        self.assertEqual(hs._omp_error_class(message), "guard")

    def test_an_interceptor_block_wins_over_its_echoed_command(self) -> None:
        message = {
            "content": 'Tool "bash" is blocked by tool policy.\n'
            "Reason: Use the `read` tool instead of cat/head/tail.\n\n"
            "Original command: jq . x.json | tail -5  # parse"
        }
        self.assertEqual(hs._omp_error_class(message), "interceptor")

    def test_an_error_kind_enum_wins_over_the_text(self) -> None:
        message = {"details": {"errorKind": "unknown_tag"}, "content": "stale anchor"}
        self.assertEqual(hs._omp_error_class(message), "unknown_tag")

    def test_a_non_enum_error_kind_falls_back_to_the_text(self) -> None:
        message = {"details": {"errorKind": "Free Text"}, "content": "Command exited with code 1"}
        self.assertEqual(hs._omp_error_class(message), "exit_code")


class OmpCdPrefixSignalTests(unittest.TestCase):
    def _signals(self, *commands: str) -> int:
        calls = [
            {"type": "toolCall", "id": f"c{i}", "name": "bash", "arguments": {"command": command}}
            for i, command in enumerate(commands)
        ]
        record = {
            "type": "message",
            "timestamp": "2026-10-26T00:00:00Z",
            "message": {"role": "assistant", "content": calls},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "2026-10-26T00-00-00-000Z_0a1b2c3d.jsonl"
            path.write_text(json.dumps(record) + "\n")
            coverage = hs.Coverage(harness="omp", root="", resolved_from="", cli_version=None)
            observations = hs.scan_omp([path], coverage)
        return sum(1 for o in observations if o.kind == "scaffold_signal" and o.name == "omp-cd-prefix")

    def test_a_leading_cd_chained_with_and_fires(self) -> None:
        self.assertEqual(self._signals("cd x && y", "  cd ~/a b && make"), 2)

    def test_other_cd_uses_do_not_fire(self) -> None:
        self.assertEqual(self._signals("cd x; y", "echo cd x && y", "git -C x log && cd y"), 0)

class PiTurnErrorTests(unittest.TestCase):
    def test_errored_assistant_turn_is_a_stop_error_abort_without_the_message(self) -> None:
        record = {
            "type": "message",
            "timestamp": "2026-12-17T00:00:00Z",
            "message": {
                "role": "assistant",
                "content": [],
                "stopReason": "error",
                "errorMessage": "SECRET-PROBE",
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "2026-12-17T00-00-00-000Z_0a1b2c3d.jsonl"
            path.write_text(json.dumps(record) + "\n")
            coverage = hs.Coverage(harness="pi", root="", resolved_from="", cli_version=None)
            observations = hs.scan_pi([path], coverage)
        aborts = [o for o in observations if o.kind == "turn_abort"]
        self.assertEqual([o.detail for o in aborts], ["stop_error"])
        self.assertNotIn("SECRET-PROBE", "".join(repr(o) for o in observations))


class ToolErrorsByModelTests(unittest.TestCase):
    def test_failed_edit_is_attributed_to_the_model_that_issued_it(self) -> None:
        records = [
            {
                "type": "message",
                "timestamp": "2026-12-17T00:00:00Z",
                "message": {
                    "role": "assistant",
                    "model": "claude-opus-5-5",
                    "content": [{"type": "toolCall", "id": "c1", "name": "edit", "arguments": {}}],
                },
            },
            {
                "type": "message",
                "timestamp": "2026-12-17T00:00:01Z",
                "message": {
                    "role": "toolResult",
                    "toolCallId": "c1",
                    "toolName": "edit",
                    "isError": True,
                    "details": {"errorKind": "unknown_tag"},
                },
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "2026-12-17T00-00-00-000Z_0a1b2c3d.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in records))
            coverage = hs.Coverage(harness="omp", root="", resolved_from="", cli_version=None)
            observations = hs.scan_omp([path], coverage)
        friction = hs.aggregate_friction([], observations)
        self.assertEqual(
            friction["tool_errors_by_model"],
            [
                {
                    "harness": "omp",
                    "name": "edit",
                    "model": "claude-opus-5-5",
                    "attempts": 1,
                    "errors": 1,
                    "classes": {"unknown_tag": 1},
                }
            ],
        )


class AbortAttributionTests(unittest.TestCase):
    def test_aborts_are_grouped_by_harness_before_reason(self) -> None:
        def abort(harness: str, reason: str) -> object:
            return hs.Obs(harness=harness, session="s", ts="", actor="system", kind="turn_abort", name="", ok=None, ms=None, detail=reason)
        friction = hs.aggregate_friction([], [abort("omp", "sighup"), abort("opencode", "message_error"), abort("omp", "sighup"), abort("omp", "")])
        self.assertEqual(friction["aborted_turns"], {"count": 4, "by_harness": {"omp": {"sighup": 2, "unknown": 1}, "opencode": {"message_error": 1}}})


class SinceWindowTests(unittest.TestCase):
    def test_records_before_cutoff_are_dropped(self) -> None:
        since = hs.parse_ts("2026-11-10T00:00:00Z")
        coverage = hs.Coverage(
            harness="omp",
            root="",
            resolved_from="default",
            cli_version=None,
            earliest="2026-11-01T00:00:00Z",
            latest="2026-11-11T00:00:00Z",
        )
        obs = [
            hs.Obs(
                harness="omp",
                session="s",
                ts=ts,
                actor="assistant",
                kind="tool_call",
                name="bash",
                ok=False,
                ms=None,
                detail="interceptor",
            )
            for ts in ("2026-11-11T00:00:00Z", "2026-11-09T00:00:00Z", "")
        ]
        kept = hs.drop_before_window(obs, coverage, since)
        self.assertEqual([o.ts for o in kept], ["2026-11-11T00:00:00Z", ""])
        self.assertTrue(any("dropped 1 observations" in g for g in coverage.gaps))
        self.assertEqual(coverage.earliest, "2026-11-11T00:00:00Z")
        self.assertEqual(coverage.latest, "2026-11-11T00:00:00Z")

if __name__ == "__main__":
    unittest.main()
