# Fix OMP agent discovery check in agent-harnesses.py verify

Decision: [2026-12-08-fix-omp-agent-discovery-check](docs/decisions/2026-12-08-fix-omp-agent-discovery-check.md)

## Steps

1. Replace the `omp task-agent list` probe in `scripts/agent-harnesses.py` with `_run_verify()` and `_verify_omp_agents()` (frontmatter name discovery against `build_inventory()["agents"]` plus zero-prompt `omp --mode rpc --no-session` ready-frame check).
2. Add unit tests in `tests/test_agent_harnesses_verify.py` and wire them into `tests/python-scripts.bats`.
3. Remove `docs/backlog/fix-omp-agent-discovery-check.md`.
4. Verify with `bats tests/python-scripts.bats`, `python3 scripts/agent-harnesses.py verify`, `just typecheck-python`, and `just lint`.
