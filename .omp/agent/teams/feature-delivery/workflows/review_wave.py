"""Two-wave scripted OMP review workflow for the feature-delivery team.

Copyright: Ben Chatelain. MIT.

Designed to run inside OMP's Python ``eval`` runtime (verified against
``omp/19.4.1`` ``agent()`` and ``wait(..., raise_errors=False)``) and also
import cleanly under ``unittest`` with stubbed ``spawn_agent`` /
``wait_handles`` callables.
"""

from __future__ import annotations

import builtins
import inspect
import json
from collections.abc import Callable, Sequence
from typing import Any

SEVERITY_ORDER: dict[str, int] = {
    "blocker": 0,
    "major": 1,
    "minor": 2,
    "nit": 3,
}

SECURITY_SEVERITY_MAP: dict[str, str] = {
    "critical": "blocker",
    "high": "blocker",
    "medium": "major",
    "low": "minor",
    "informational": "nit",
}

TESTER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["commands_run", "passed", "failures"],
    "properties": {
        "commands_run": {"type": "array", "items": {"type": "string"}},
        "passed": {"type": "boolean"},
        "failures": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["command", "excerpt"],
                "properties": {
                    "command": {"type": "string"},
                    "excerpt": {"type": "string"},
                },
            },
        },
    },
}

REVIEWER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["verdict", "findings"],
    "properties": {
        "verdict": {"type": "string", "enum": ["approve", "changes_requested"]},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["severity", "path", "line", "issue", "fix"],
                "properties": {
                    "severity": {
                        "type": "string",
                        "enum": ["blocker", "major", "minor", "nit"],
                    },
                    "path": {"type": "string"},
                    "line": {"type": "integer"},
                    "issue": {"type": "string"},
                    "fix": {"type": "string"},
                },
            },
        },
    },
}

# Bundled `security-reviewer` incrementally yields optional sections such as
# `coverage_summary`, `reviewed_paths`, `deferred`, finding metadata
# (`rule_id`, `confidence`, `category`, `cwe`, `evidence`, `anchor`), and
# location fields (`end_line`, `role`). Keep `additionalProperties` open so
# OMP's output-schema validator does not reject those sections.
SECURITY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["findings"],
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["severity", "title", "summary", "locations"],
                "properties": {
                    "severity": {
                        "type": "string",
                        "enum": [
                            "critical",
                            "high",
                            "medium",
                            "low",
                            "informational",
                        ],
                    },
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "remediation": {"type": "string"},
                    "locations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["path", "start_line"],
                            "properties": {
                                "path": {"type": "string"},
                                "start_line": {"type": "integer"},
                            },
                        },
                    },
                },
            },
        },
    },
}


def _output_contract(required_fields: str, nested_note: str = "") -> str:
    """Build the mandatory yield envelope contract per subagent-output-schema-contract."""
    line = (
        'Output contract: finish by calling yield with {"data": {...}} on '
        'success (or {"error": "<message>"} if you cannot complete the task). '
        f"The data object must include these required fields verbatim: {required_fields}. "
        'Do not wrap the object in an extra "result" key.'
    )
    if nested_note:
        line = f"{line} {nested_note}"
    return line


def build_tester_prompt(
    *,
    repo_root: str,
    base_sha: str,
    plan_path: str = "PLAN.md",
    context_note: str = "",
) -> str:
    """Build the Wave 1 prompt for ``delivery-tester``."""
    lines = [
        f"Repository root: {repo_root}",
        f"Base commit: {base_sha}",
        f"Plan path: {plan_path}",
        (
            "Rules: read-only check run only. Pass the repository root as bash's "
            "cwd parameter on every call; never cd. Do not create, edit, or delete "
            "files, and never commit, push, stash, switch branches, or otherwise "
            "write git refs or the index."
        ),
        (
            "Task: discover and run the repository's check-only tests and linters "
            "for the current change and report results without applying fixes."
        ),
    ]
    if context_note:
        lines.append(f"Context: {context_note}")
    lines.append(
        _output_contract(
            "commands_run, passed, failures",
            "Each failures[] entry must include: command, excerpt.",
        )
    )
    return "\n".join(lines)


def build_reviewer_prompt(
    *,
    repo_root: str,
    base_sha: str,
    plan_path: str = "PLAN.md",
    task_headings: Sequence[str] = (),
) -> str:
    """Build the Wave 1 prompt for ``delivery-reviewer``."""
    lines = [
        f"Repository root: {repo_root}",
        f"Base commit: {base_sha}",
        f"Plan path: {plan_path} (read for requirements only; never raise findings about it)",
        (
            "Rules: read-only review. Pass the repository root as bash's cwd "
            "parameter on every call; never cd. Do not create, edit, or delete "
            "files, and never write git refs or the index."
        ),
        (
            f"Task: review `git diff {base_sha} -- ':!{plan_path}'` plus untracked "
            f"files listed by `git status --porcelain` (excluding `{plan_path}`) "
            "and report severity-ranked findings."
        ),
    ]
    if task_headings:
        lines.append("Plan tasks under review:")
        lines.extend(f"- {heading}" for heading in task_headings)
    lines.append(
        _output_contract(
            "verdict, findings",
            "Each findings[] entry must include: severity, path, line, issue, fix.",
        )
    )
    return "\n".join(lines)


def build_security_prompt(
    *,
    repo_root: str,
    base_sha: str,
    changed_files: Sequence[str],
    deleted_files: Sequence[str] = (),
) -> str:
    """Build the Wave 1 prompt for bundled ``security-reviewer``."""
    changed_text = ", ".join(changed_files) if changed_files else "(none)"
    deleted_text = ", ".join(deleted_files) if deleted_files else "(none)"
    lines = [
        f"Repository root: {repo_root}",
        f"Base commit: {base_sha}",
        (
            "Rules: read-only security review. Read the changed files directly "
            "(pass the repository root as bash's cwd parameter if running shell "
            "commands; never cd); do not edit files or modify git state."
        ),
        f"Changed files to audit: {changed_text}",
        f"Deleted files (cannot be read): {deleted_text}",
        (
            "Task: review the changed files for security vulnerabilities "
            "(secrets, injection, unsafe shell/file handling, permission bypasses) "
            "and return structured findings."
        ),
        _output_contract(
            "findings",
            (
                "Each findings[] entry must include: severity, title, summary, "
                "locations (each with path, start_line), and optional remediation."
            ),
        ),
    ]
    return "\n".join(lines)


def _as_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return default


def _raw_fallback_text(raw: Any) -> str:
    try:
        return json.dumps(raw, sort_keys=True, ensure_ascii=False)
    except TypeError:
        return str(raw)


def normalize_delivery_finding(raw: Any) -> dict[str, Any]:
    """Normalize one ``delivery-reviewer`` finding without ever dropping entries."""
    if not isinstance(raw, dict):
        return {
            "source": "delivery-reviewer",
            "severity": "major",
            "path": "unknown",
            "line": 0,
            "issue": _raw_fallback_text(raw),
            "fix": "see review finding",
        }
    raw_sev = str(raw.get("severity", "")).strip().lower()
    severity = raw_sev if raw_sev in SEVERITY_ORDER else "major"
    path = raw.get("path")
    norm_path = path.strip() if isinstance(path, str) and path.strip() else "unknown"
    line = _as_int(raw.get("line"), default=0)
    issue = raw.get("issue")
    norm_issue = (
        issue.strip()
        if isinstance(issue, str) and issue.strip()
        else _raw_fallback_text(raw)
    )
    fix = raw.get("fix")
    norm_fix = (
        fix.strip() if isinstance(fix, str) and fix.strip() else "see review finding"
    )
    return {
        "source": "delivery-reviewer",
        "severity": severity,
        "path": norm_path,
        "line": line,
        "issue": norm_issue,
        "fix": norm_fix,
    }


def normalize_security_finding(raw: Any) -> dict[str, Any]:
    """Normalize one ``security-reviewer`` finding per deliver.md severity rules."""
    if not isinstance(raw, dict):
        return {
            "source": "security-reviewer",
            "severity": "major",
            "path": "unknown",
            "line": 0,
            "issue": _raw_fallback_text(raw),
            "fix": "see security finding",
        }
    raw_sev = str(raw.get("severity", "")).strip().lower()
    severity = SECURITY_SEVERITY_MAP.get(raw_sev, "major")

    norm_path = "unknown"
    line = 0
    locations = raw.get("locations")
    if isinstance(locations, list) and locations:
        first = locations[0]
        if isinstance(first, dict):
            loc_path = first.get("path")
            if isinstance(loc_path, str) and loc_path.strip():
                norm_path = loc_path.strip()
            line = _as_int(first.get("start_line"), default=0)

    title = raw.get("title")
    summary = raw.get("summary")
    parts = [
        part.strip()
        for part in (title, summary)
        if isinstance(part, str) and part.strip()
    ]
    norm_issue = ": ".join(parts) if parts else _raw_fallback_text(raw)

    remediation = raw.get("remediation")
    norm_fix = (
        remediation.strip()
        if isinstance(remediation, str) and remediation.strip()
        else "see security finding"
    )
    return {
        "source": "security-reviewer",
        "severity": severity,
        "path": norm_path,
        "line": line,
        "issue": norm_issue,
        "fix": norm_fix,
    }


def _coerce_dict(
    branch: str, result: Any, errors: list[dict[str, str]]
) -> dict[str, Any] | None:
    """Validate one branch result; isolate exceptions or non-dict payloads into errors."""
    if isinstance(result, BaseException):
        errors.append({"branch": branch, "error": str(result) or type(result).__name__})
        return None
    if isinstance(result, dict):
        if "error" in result and len(result) == 1 and isinstance(result["error"], str):
            errors.append({"branch": branch, "error": result["error"]})
            return None
        return result
    errors.append(
        {
            "branch": branch,
            "error": f"expected dict result, got {type(result).__name__}",
        }
    )
    return None


def aggregate_review_wave(
    tester_result: Any,
    reviewer_result: Any,
    security_result: Any,
) -> dict[str, Any]:
    """Wave 2 aggregation: normalize findings, isolate branch errors, compute verdict."""
    errors: list[dict[str, str]] = []
    findings: list[dict[str, Any]] = []
    passed_checks: bool | None = None
    commands_run: list[str] = []
    check_failures: list[dict[str, str]] = []
    reviewer_rejected = False

    tester = _coerce_dict("delivery-tester", tester_result, errors)
    if tester is not None:
        raw_passed = tester.get("passed")
        if isinstance(raw_passed, bool):
            passed_checks = raw_passed
        else:
            errors.append(
                {
                    "branch": "delivery-tester",
                    "error": "missing boolean 'passed' field",
                }
            )
        raw_cmds = tester.get("commands_run")
        if isinstance(raw_cmds, list):
            commands_run = [str(cmd) for cmd in raw_cmds]
        raw_failures = tester.get("failures")
        if isinstance(raw_failures, list):
            for entry in raw_failures:
                if isinstance(entry, dict):
                    check_failures.append(
                        {
                            "command": str(entry.get("command", "unknown")),
                            "excerpt": str(entry.get("excerpt", "")),
                        }
                    )
                else:
                    check_failures.append(
                        {"command": "unknown", "excerpt": _raw_fallback_text(entry)}
                    )

    reviewer = _coerce_dict("delivery-reviewer", reviewer_result, errors)
    if reviewer is not None:
        if reviewer.get("verdict") == "changes_requested":
            reviewer_rejected = True
        if "findings" not in reviewer:
            errors.append(
                {
                    "branch": "delivery-reviewer",
                    "error": "missing required 'findings' field",
                }
            )
        elif isinstance(reviewer["findings"], list):
            findings.extend(
                normalize_delivery_finding(item) for item in reviewer["findings"]
            )
        else:
            errors.append(
                {
                    "branch": "delivery-reviewer",
                    "error": "'findings' field is not a list",
                }
            )

    security = _coerce_dict("security-reviewer", security_result, errors)
    if security is not None:
        raw_sec = security.get("findings")
        if raw_sec is None:
            raw_sec = []
        if isinstance(raw_sec, list):
            findings.extend(normalize_security_finding(item) for item in raw_sec)
        else:
            errors.append(
                {
                    "branch": "security-reviewer",
                    "error": "'findings' field is not a list",
                }
            )

    findings.sort(
        key=lambda item: (
            SEVERITY_ORDER.get(item["severity"], 99),
            item["path"],
            item["line"],
            item["source"],
        )
    )
    blockers = [item for item in findings if item["severity"] == "blocker"]

    if blockers or passed_checks is False or reviewer_rejected:
        verdict = "changes_requested"
    elif errors:
        verdict = "degraded"
    else:
        verdict = "approve"

    return {
        "verdict": verdict,
        "passed_checks": passed_checks,
        "commands_run": commands_run,
        "check_failures": check_failures,
        "findings": findings,
        "blockers": blockers,
        "errors": errors,
    }


def _resolve_eval_callable(
    explicit: Callable[..., Any] | None,
    name: str,
) -> Callable[..., Any]:
    """Resolve an OMP ``eval`` prelude helper from explicit arg, globals, caller frames, or builtins."""
    if explicit is not None:
        return explicit
    local_candidate = globals().get(name)
    if callable(local_candidate):
        return local_candidate
    frame = inspect.currentframe()
    try:
        cursor = frame.f_back if frame is not None else None
        while cursor is not None:
            candidate = cursor.f_globals.get(name)
            if callable(candidate):
                return candidate
            cursor = cursor.f_back
    finally:
        del frame
    builtin_candidate = getattr(builtins, name, None)
    if callable(builtin_candidate):
        return builtin_candidate
    raise RuntimeError(
        f"OMP eval prelude helper '{name}' is unavailable; pass it explicitly "
        "when running outside OMP eval."
    )


def _collect_handles(
    handles: list[Any],
    *,
    wait_fn: Callable[..., list[Any]],
    timeout: float | None,
) -> list[Any]:
    """Wait on handles while isolating ``TimeoutError`` and ``ValueError`` per handle.

    In ``omp/19.4.1`` ``prelude.py``, ``wait(..., raise_errors=False)`` catches
    only ``RuntimeError`` (failed/cancelled). A timed-out handle raises
    ``TimeoutError`` and a non-JSON permissive text payload raises
    ``json.JSONDecodeError`` (``ValueError``), which would discard completed
    sibling results unless caught and collected per handle.
    """
    try:
        results = wait_fn(handles, timeout=timeout, raise_errors=False)
    except (TimeoutError, ValueError) as wave_error:
        collected: list[Any] = []
        for handle in handles:
            try:
                single = wait_fn([handle], timeout=0, raise_errors=False)
                if len(single) == 1:
                    collected.append(single[0])
                else:
                    collected.append(
                        RuntimeError(
                            f"wait() returned {len(single)} results for 1 handle"
                        )
                    )
            except (TimeoutError, ValueError, RuntimeError) as handle_error:
                collected.append(handle_error)
        if not any(isinstance(item, BaseException) for item in collected):
            return [wave_error for _ in handles]
        return collected
    if len(results) != len(handles):
        raise RuntimeError(
            f"wait() returned {len(results)} results for {len(handles)} review-wave handles"
        )
    return results


def run_review_wave(
    base_sha: str,
    changed_files: Sequence[str],
    deleted_files: Sequence[str] = (),
    *,
    repo_root: str = ".",
    plan_path: str = "PLAN.md",
    task_headings: Sequence[str] = (),
    context_note: str = "",
    timeout: float | None = None,
    spawn_agent: Callable[..., Any] | None = None,
    wait_handles: Callable[..., list[Any]] | None = None,
) -> dict[str, Any]:
    """Execute the 2-wave review pipeline and return the aggregated report.

    Wave 1 spawns ``delivery-tester``, ``delivery-reviewer``, and
    ``security-reviewer`` concurrently via OMP's ``agent()`` helper and waits
    with ``wait(handles, timeout=timeout, raise_errors=False)`` plus per-handle
    fallback on ``TimeoutError`` / ``ValueError`` so a single branch failure
    does not discard sibling results.
    Wave 2 normalizes and aggregates findings and errors deterministically.
    """
    agent_fn = _resolve_eval_callable(spawn_agent, "agent")
    wait_fn = _resolve_eval_callable(wait_handles, "wait")

    tester_handle = agent_fn(
        build_tester_prompt(
            repo_root=repo_root,
            base_sha=base_sha,
            plan_path=plan_path,
            context_note=context_note,
        ),
        agent="delivery-tester",
        label="review-wave:tester",
        schema=TESTER_SCHEMA,
        schema_mode="permissive",
    )
    reviewer_handle = agent_fn(
        build_reviewer_prompt(
            repo_root=repo_root,
            base_sha=base_sha,
            plan_path=plan_path,
            task_headings=task_headings,
        ),
        agent="delivery-reviewer",
        label="review-wave:reviewer",
        schema=REVIEWER_SCHEMA,
        schema_mode="permissive",
    )
    security_handle = agent_fn(
        build_security_prompt(
            repo_root=repo_root,
            base_sha=base_sha,
            changed_files=changed_files,
            deleted_files=deleted_files,
        ),
        agent="security-reviewer",
        label="review-wave:security",
        schema=SECURITY_SCHEMA,
        schema_mode="permissive",
    )

    results = _collect_handles(
        [tester_handle, reviewer_handle, security_handle],
        wait_fn=wait_fn,
        timeout=timeout,
    )
    return aggregate_review_wave(results[0], results[1], results[2])
