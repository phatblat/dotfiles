# Scripted OMP review-wave workflow

## Issue

This decision extends [2026-10-11-omp-feature-delivery-team](./2026-10-11-omp-feature-delivery-team.md).

OMP's Python `eval` runtime (verified against `omp/19.4.1`, `packages/coding-agent/src/prompts/tools/eval-agents.md` and `packages/coding-agent/src/eval/py/prelude.py`) supports spawning parallel subagent DAG waves via `agent(..., schema=..., schema_mode=...)` and collecting them with `wait(handles, timeout=..., raise_errors=False)` so a single branch failure returns a `RuntimeError` in its slot without cancelling sibling results. Currently `.omp/agent/teams/feature-delivery/commands/deliver.md` runs Phase 3 (testing) and Phase 4 (code review + security review) through prompt-driven `task` calls where severity normalization, blocker gating, and partial-failure handling live only in prose instructions.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- `omp/19.4.1` Python `eval` injects synchronous `agent(prompt, *, agent=..., label=None, schema=None, schema_mode=None)` and `wait(handles, timeout=None, *, raise_errors=True)` into the cell's `globals()` (`_STATE.user_ns`). `wait(..., raise_errors=False)` catches `RuntimeError` (failed/cancelled), while `TimeoutError` and `json.JSONDecodeError` must be isolated around `wait()` so completed sibling results are preserved.
- Every spawned subagent with a `schema` must receive an explicit prompt-side yield contract matching `.omp/agent/managed-skills/subagent-output-schema-contract/SKILL.md` (`{"data": {...}}` / `{"error": "<message>"}` with required fields listed verbatim), and `SECURITY_SCHEMA` must leave `additionalProperties` open so bundled `security-reviewer`'s incremental yield sections are accepted.
- Per [2026-10-11-omp-feature-delivery-team](./2026-10-11-omp-feature-delivery-team.md) clause 7, `scripts/agent-harnesses.py` remains untouched; the workflow lives inside `.omp/agent/teams/feature-delivery/` and is deployed via `just home-spec`.
- Unit tests must exercise Wave 1 prompt/schema dispatch, Wave 2 severity normalization (`delivery-reviewer` `blocker` + `security-reviewer` `critical`/`high`), and per-branch failure isolation without invoking a live LLM.

## Argument

Add one concrete, deterministic 2-wave review workflow under `.omp/agent/teams/feature-delivery/workflows/review_wave.py` paired with a slash command `.omp/agent/teams/feature-delivery/commands/review-wave.md` and cross-reference it from `deliver.md`. **Chosen.** Keeps the orchestration logic testable as plain Python (`unittest` + `basedpyright` + `ruff`), directly executable from OMP's Python `eval` tool via `import` / `%load`, and strictly scoped to read-only review/test specialists (`delivery-tester`, `delivery-reviewer`, `security-reviewer`).

Build a general workflow DSL or move all `/deliver` phases into a single monolithic script. **Rejected**: speculative abstraction before a single real workflow has proven its value, and interactive human gates (Gate 1 / Gate 2) belong in the lead session rather than inside an `eval` cell.

## Architectural Decision

1. Add `.omp/agent/teams/feature-delivery/workflows/review_wave.py` implementing:
   - Explicit JSON schemas (`TESTER_SCHEMA`, `REVIEWER_SCHEMA`, `SECURITY_SCHEMA`) and prompt builders embedding the `subagent-output-schema-contract` yield directive.
   - Wave 1 parallel dispatch (`run_review_wave(...)`) resolving `agent`/`wait` from explicit arguments or the caller's `eval` `globals()`, spawning `delivery-tester`, `delivery-reviewer`, and `security-reviewer` through `agent(..., schema=..., schema_mode="permissive")`, and collecting via `wait(handles, timeout=timeout, raise_errors=False)` with per-handle fallback on `TimeoutError`/`ValueError`.
   - Wave 2 deterministic aggregation (`aggregate_review_wave(...)`) normalizing `delivery-reviewer` findings and `security-reviewer` findings (`critical`/`high` → `blocker`, `medium` → `major`, `low` → `minor`, `informational` → `nit`, malformed/missing fields preserved with fallback `major` severity), requiring `findings` on `delivery-reviewer` and honoring `verdict == "changes_requested"`, isolating branch failures into `errors[]`, and computing a single `verdict` (`approve` / `changes_requested` / `degraded`).
2. Add `.omp/agent/teams/feature-delivery/commands/review-wave.md` documenting the `/review-wave` slash command entry point (preflight ref/tree snapshot, `eval` invocation, and post-wave checks) and cross-reference it in `.omp/agent/teams/feature-delivery/commands/deliver.md`.
3. Add non-LLM unit tests (`tests/test_omp_review_wave.py`, wired into `tests/python-scripts.bats`) covering schema prompts, severity normalization, malformed-finding fallback, partial-failure isolation, and Wave 1/Wave 2 execution with stubbed `agent`/`wait`, and verify `/review-wave` registers cleanly via `omp --mode rpc --no-session`.
4. Register the new tracked files in `.config/mise/conf.d/dotfiles.toml` via `just home-spec`.

## Consequences

- Running `/review-wave` in OMP executes `delivery-tester`, `delivery-reviewer`, and `security-reviewer` concurrently inside one Python `eval` wave with deterministic severity normalization and failure isolation.
- `tests/test_omp_review_wave.py` verifies the aggregation, normalization, and error-isolation contract on every CI run without LLM spend.

## Positions

- **Build a general multi-workflow framework before automating a single wave.** Rejected: speculative abstraction with no validated workflow yet.
- **Move interactive Gate 1 / Gate 2 phases into Python `eval`.** Rejected: human approval gates belong in the lead conversation, not inside a headless script.

## References

- [2026-10-11-omp-feature-delivery-team](./2026-10-11-omp-feature-delivery-team.md) — defines the `feature-delivery` package, member schemas, and security severity mapping
