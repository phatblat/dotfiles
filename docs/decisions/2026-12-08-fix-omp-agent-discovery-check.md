# Fix OMP agent discovery check in agent-harnesses.py verify

## Issue

`command_verify()` in `scripts/agent-harnesses.py` shells out to `omp task-agent list` with a 5-second timeout and counts `"Expert"` occurrences (`>= 6`). On `omp/19.4.1`, `task-agent` is not a subcommand, so `omp` interprets `"task-agent list"` as a positional user prompt, opens a live model turn, and hits `subprocess.TimeoutExpired` with an unhandled traceback. In addition, the `"Expert" >= 6` heuristic is obsolete: `.omp/agent/agents/` now holds 15 generated agents, only two of which contain `"Expert"`.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- `scripts/agent-harnesses.py` is in `[control_plane]` and must be patched by a human rather than edited directly by an agent.
- `omp/19.4.1` (`docs/rpc.md`, `docs/task-agent-discovery.md`) exposes no `get_task_agents` RPC method, and `omp agents` only provides `unpack`. However, `omp --mode rpc --no-session` emits a `{ "type": "ready" }` frame immediately with zero LLM spend, and OMP discovers user agents by frontmatter from `~/.omp/agent/agents/*.md`.
- `command_verify()` must never start a model turn, must catch `subprocess.TimeoutExpired` and `OSError` cleanly, and must return a non-zero exit code when any check fails.

## Argument

Replace `omp task-agent list` with a helper (`_verify_omp_agents()`) that (1) parses frontmatter `name:` across `OMP_AGENT / "agents"/*.md` and compares the discovered set against `build_inventory()["agents"]` (all 15 generated specialist agents) and (2) verifies the `omp` binary boots non-interactively via `omp --mode rpc --no-session` (reading the `ready` frame with a bounded timeout and catching `subprocess.TimeoutExpired` / `OSError`). This eliminates accidental LLM turns, removes the broken `"Expert" >= 6` heuristic, and makes `verify` fast, deterministic, and unit-testable.

## Architectural Decision

1. Replace the `omp task-agent list` block in `command_verify()` (`scripts/agent-harnesses.py`) with `_run_verify()` and `_verify_omp_agents()`, which:
   - Compares agent names parsed from `OMP_AGENT / "agents"/*.md` frontmatter against expected specialist IDs from `build_inventory()["agents"]`, reporting any missing agents and returning non-zero if any are absent.
   - Probes `omp --mode rpc --no-session` with `{"id":"1","type":"get_available_commands"}\n` on stdin and checks for a `"type":"ready"` frame, catching `subprocess.TimeoutExpired` and `OSError` gracefully.
   - Returns exit code `1` from `command_verify()` when any file check or OMP verification fails.
2. Add unit tests in `tests/test_agent_harnesses_verify.py` (wired into `tests/python-scripts.bats`) covering healthy discovery, missing agent detection, RPC timeout handling, and missing ready frames.

## Consequences

- `python3 scripts/agent-harnesses.py verify` completes quickly without invoking a model turn or crashing on timeout.
- Adding or removing a specialist agent in `.codex/agents/` automatically updates the expected set checked by `verify`.
- `command_verify()` now fails non-zero when required artifacts or OMP checks fail instead of unconditionally returning `0`.

## Positions

- **Wait for an upstream `omp agents list` CLI command.** Rejected: leaves `just harness-verify` broken and firing unguarded prompts whenever run.
- **Drop CLI checks from `command_verify()` completely.** Rejected: verifying that the installed `omp` binary boots cleanly without errors catches broken configs and extensions early.

## Errata

- **2026-12-10:** In `## Positions`, `just harness-verify` should read `python3 scripts/agent-harnesses.py verify` (there is no `harness-verify` just recipe).
