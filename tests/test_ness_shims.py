#!/usr/bin/env python3
"""Dotfiles policy-corpus and shim-conformance tests against ~/.local/bin/ness.

Replaces crates/ness/tests/corpus.rs now that ness lives in phatblat/ness
(decision 2026-10-12-extract-ness-to-its-own-repository, clause 4).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class _InvalidJson:
    raw: str


REPO_ROOT = Path(__file__).resolve().parent.parent
POLICY_PATH = REPO_ROOT / ".config" / "ness" / "policy.toml"
CASES_DIR = REPO_ROOT / ".config" / "ness" / "cases"
HOOK_CORPUS_DIR = REPO_ROOT / "tests" / "fixtures" / "ness" / "hook_corpus"

SHIMS: dict[str, str] = {
    "claude-bash": ".claude/hooks/scripts/bash-guard.sh",
    "claude-write": ".claude/hooks/scripts/write-guard.sh",
    "codex-bash": ".codex/hooks/scripts/bash-guard.sh",
    "codex-write": ".codex/hooks/scripts/write-guard.sh",
    "crush": ".config/crush/hooks/harness-guard.sh",
    "antigravity": ".agents/harness/adapters/antigravity/scripts/harness-guard.sh",
}


def resolve_ness_bin() -> Path:
    env_bin = os.environ.get("NESS_BIN", "")
    if env_bin:
        return Path(env_bin).expanduser()
    return Path.home() / ".local" / "bin" / "ness"


def require_installed() -> bool:
    return os.environ.get("NESS_REQUIRE_INSTALLED", "") == "1"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json_dir(directory: Path) -> list[tuple[str, dict[str, Any]]]:
    entries: list[tuple[str, dict[str, Any]]] = []
    for path in sorted(directory.glob("*.json")):
        entries.append((path.name, json.loads(path.read_text(encoding="utf-8"))))
    return entries


def build_fake_home(tmp_dir: Path, ness_bin: Path | None) -> Path:
    cfg = tmp_dir / ".config" / "ness"
    cases_out = cfg / "cases"
    state = tmp_dir / ".local" / "state" / "ness"
    cases_out.mkdir(parents=True, exist_ok=True)
    state.mkdir(parents=True, exist_ok=True)

    policy_bytes = POLICY_PATH.read_bytes()
    (cfg / "policy.toml").write_bytes(policy_bytes)

    applied_cases: dict[str, str] = {}
    for path in sorted(CASES_DIR.glob("*.json")):
        raw = path.read_bytes()
        (cases_out / path.name).write_bytes(raw)
        applied_cases[path.name] = sha256_hex(raw)

    applied = {
        "policy_sha256": sha256_hex(policy_bytes),
        "applied_at": "2026-01-01T00:00:00Z",
        "cases": applied_cases,
    }
    (state / "applied.json").write_text(json.dumps(applied, indent=2), encoding="utf-8")

    if ness_bin is not None:
        bin_dir = tmp_dir / ".local" / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        dest = bin_dir / "ness"
        # Copy, never symlink: ness canonicalizes paths before matching [control_plane].
        shutil.copy2(ness_bin, dest)
        dest.chmod(0o755)
    return tmp_dir


def isolated_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = str(home)
    env["XDG_CONFIG_HOME"] = str(home / ".config")
    env["XDG_STATE_HOME"] = str(home / ".local" / "state")
    return env


def run_shim(shim: str, payload: dict[str, Any], home: Path) -> tuple[int, Any, str]:
    script = REPO_ROOT / SHIMS[shim]
    proc = subprocess.run(
        ["bash", str(script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=REPO_ROOT,
        env=isolated_env(home),
        check=False,
    )
    stdout_s = proc.stdout.strip()
    parsed: Any = None
    if stdout_s:
        try:
            parsed = json.loads(stdout_s)
        except json.JSONDecodeError:
            parsed = _InvalidJson(stdout_s)
    return proc.returncode, parsed, proc.stderr.strip()


def init_main_branch_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    git_env.update(
        {
            "HOME": str(repo.parent),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "ness-test",
            "GIT_AUTHOR_EMAIL": "ness-test@example.com",
            "GIT_COMMITTER_NAME": "ness-test",
            "GIT_COMMITTER_EMAIL": "ness-test@example.com",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "commit.gpgsign",
            "GIT_CONFIG_VALUE_0": "false",
        }
    )
    subprocess.run(
        ["git", "init", "-q", "-b", "main"],
        text=True,
        capture_output=True,
        cwd=repo,
        env=git_env,
        check=True,
    )
    empty_tree = subprocess.run(
        ["git", "mktree"],
        input="",
        text=True,
        capture_output=True,
        cwd=repo,
        env=git_env,
        check=True,
    ).stdout.strip()
    prev: str | None = None
    for i in range(100):
        cmd = ["git", "commit-tree", empty_tree, "-m", f"commit {i}"]
        if prev is not None:
            cmd.extend(["-p", prev])
        prev = subprocess.run(
            cmd,
            text=True,
            capture_output=True,
            cwd=repo,
            env=git_env,
            check=True,
        ).stdout.strip()
    assert prev is not None
    subprocess.run(
        ["git", "update-ref", "refs/heads/main", prev],
        text=True,
        capture_output=True,
        cwd=repo,
        env=git_env,
        check=True,
    )
    subprocess.run(
        ["git", "checkout", "-q", "main"],
        text=True,
        capture_output=True,
        cwd=repo,
        env=git_env,
        check=True,
    )


class TestNessShimsFailClosed(unittest.TestCase):
    def test_shims_fail_closed_without_ness(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ness-fail-closed-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=None)
            mismatches: list[str] = []

            bash_payload: dict[str, Any] = {"tool_input": {"command": "git status"}}
            for shim in (
                "claude-bash",
                "claude-write",
                "codex-bash",
                "codex-write",
            ):
                code, out, stderr = run_shim(shim, bash_payload, home)
                raw_hook_out = (
                    out.get("hookSpecificOutput") if isinstance(out, dict) else None
                )
                hook_out = raw_hook_out if isinstance(raw_hook_out, dict) else {}
                if (
                    code != 0
                    or hook_out.get("permissionDecision") != "deny"
                    or "not installed"
                    not in str(hook_out.get("permissionDecisionReason", ""))
                ):
                    mismatches.append(
                        f"{shim}: exit {code} stdout {out} stderr {stderr!r}"
                    )

            code, out, stderr = run_shim("crush", bash_payload, home)
            if code != 2 or out is not None or "not installed" not in stderr:
                mismatches.append(f"crush: exit {code} stdout {out} stderr {stderr!r}")

            agy_payload: dict[str, Any] = {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "git status"},
                }
            }
            code, out, stderr = run_shim("antigravity", agy_payload, home)
            if (
                code != 0
                or not isinstance(out, dict)
                or out.get("decision") != "deny"
                or "not installed" not in str(out.get("reason", ""))
            ):
                mismatches.append(
                    f"antigravity: exit {code} stdout {out} stderr {stderr!r}"
                )

            self.assertEqual(mismatches, [], "\n".join(mismatches))


class TestNessPolicyAndShims(unittest.TestCase):
    ness_bin: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls.ness_bin = resolve_ness_bin()
        if not (cls.ness_bin.is_file() and os.access(cls.ness_bin, os.X_OK)):
            msg = (
                f"ness binary not installed at {cls.ness_bin} (run: just ness-install)"
            )
            if require_installed():
                raise AssertionError(msg)
            raise unittest.SkipTest(msg)

    def test_policy_check_and_guard_corpus_pass(self) -> None:
        cases = load_json_dir(CASES_DIR)
        self.assertGreaterEqual(len(cases), 200)
        with tempfile.TemporaryDirectory(prefix="ness-policy-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            proc = subprocess.run(
                [str(home / ".local" / "bin" / "ness"), "policy", "check"],
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                env=isolated_env(home),
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("schema: ok", proc.stdout)
            self.assertIn("verdict diff: 0 case(s)", proc.stdout)

    def test_hook_corpus_matches_expected(self) -> None:
        cases = load_json_dir(HOOK_CORPUS_DIR)
        self.assertGreaterEqual(len(cases), 46)
        with tempfile.TemporaryDirectory(prefix="ness-hooks-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            mismatches: list[str] = []
            for name, case in cases:
                expected = case["expected"]
                expected_stderr = expected.get("stderr")
                code, out, stderr = run_shim(case["shim"], case["payload"], home)
                bad = code != expected["exit"] or out != expected.get("stdout")
                if expected_stderr is not None:
                    bad = bad or stderr != expected_stderr
                if bad:
                    stderr_part = (
                        f" stderr {expected_stderr!r}"
                        if expected_stderr is not None
                        else ""
                    )
                    mismatches.append(
                        f"{name}: expected exit {expected['exit']} "
                        f"stdout {expected.get('stdout')}{stderr_part}; "
                        f"got exit {code} stdout {out} stderr {stderr!r}"
                    )
            self.assertEqual(mismatches, [], "\n".join(mismatches))

    def test_reshaped_corpus_matches_shims(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ness-reshaped-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            mismatches: list[str] = []
            checked = 0
            for name, case in load_json_dir(CASES_DIR):
                harness = case["harness"]
                tool = case["tool"]
                if harness not in ("claude", "codex") or tool not in (
                    "bash",
                    "write",
                ):
                    continue
                checked += 1
                shim = f"{harness}-{tool}"
                payload: dict[str, Any]
                if tool == "bash":
                    payload = {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Bash",
                        "tool_input": {"command": case.get("command") or ""},
                    }
                else:
                    payload = {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Write",
                        "tool_input": {
                            "file_path": case.get("path") or "",
                            "content": case.get("content") or "",
                        },
                    }
                decision = case["expected"]["decision"]
                reason = case["expected"]["reason"]
                expected_stdout: Any
                if decision == "deny":
                    expected_stdout = {
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": reason,
                        }
                    }
                elif decision == "warn" and tool == "bash":
                    expected_stdout = {"systemMessage": reason}
                else:
                    expected_stdout = None
                code, out, stderr = run_shim(shim, payload, home)
                if code != 0 or out != expected_stdout:
                    mismatches.append(
                        f"{name} via {shim}: expected exit 0 "
                        f"stdout {expected_stdout}; got exit {code} "
                        f"stdout {out} stderr {stderr!r}"
                    )
            self.assertGreater(checked, 0)
            self.assertEqual(mismatches, [], "\n".join(mismatches))

    def test_main_branch_commit_warning_forwards_cwd(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ness-cwd-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            repo = home / "repo"
            init_main_branch_repo(repo)
            repo_str = str(repo)
            mismatches: list[str] = []

            agy_payload: dict[str, Any] = {
                "toolCall": {
                    "name": "run_command",
                    "args": {
                        "CommandLine": "git commit -m test",
                        "Cwd": repo_str,
                    },
                },
                "workspacePaths": [repo_str],
            }
            code, out, stderr = run_shim("antigravity", agy_payload, home)
            if code != 0 or out is not None or "protected 'main' branch" not in stderr:
                mismatches.append(
                    f"antigravity: exit {code} stdout {out} stderr {stderr!r}"
                )

            crush_payload: dict[str, Any] = {
                "tool_name": "run_terminal_command",
                "tool_input": {"command": "git commit -m test"},
                "cwd": repo_str,
            }
            code, out, stderr = run_shim("crush", crush_payload, home)
            if code != 0 or out is not None or "protected 'main' branch" not in stderr:
                mismatches.append(f"crush: exit {code} stdout {out} stderr {stderr!r}")

            self.assertEqual(mismatches, [], "\n".join(mismatches))


if __name__ == "__main__":
    unittest.main()
