# Plan: 2026-12-08-scripted-omp-review-wave-workflow

**Decision:** [2026-12-08-scripted-omp-review-wave-workflow](docs/decisions/2026-12-08-scripted-omp-review-wave-workflow.md)

## Tasks

- [ ] Implement `.omp/agent/teams/feature-delivery/workflows/review_wave.py` with Wave 1 parallel dispatch (`delivery-tester`, `delivery-reviewer`, `security-reviewer`) via `agent(..., schema=..., schema_mode="permissive")` + `wait(..., raise_errors=False)` and Wave 2 severity normalization and failure isolation.
- [ ] Add `.omp/agent/teams/feature-delivery/commands/review-wave.md` and cross-reference it in `.omp/agent/teams/feature-delivery/commands/deliver.md`.
- [ ] Add `tests/test_omp_review_wave.py` wired into `tests/python-scripts.bats` covering prompt contracts, severity mapping, malformed-finding fallback, and partial-failure isolation without LLM calls.
- [ ] Probe `/review-wave` registration via `omp --mode rpc --no-session -e <worktree-package>`, run `just home-spec` and `just generate-omp-profiles --check`, and remove `docs/backlog/scripted-omp-agent-workflows.md`.

## Verification

- `bats tests/python-scripts.bats tests/omp-profiles.bats`
- `just typecheck-python`
- `just home-spec-check`
- `just lint`
- `omp --mode rpc --no-session -e <worktree>/.omp/agent/teams/feature-delivery` confirms `review-wave` command is registered.

## Status

In progress.
