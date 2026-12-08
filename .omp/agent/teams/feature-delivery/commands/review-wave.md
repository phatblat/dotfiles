---
description: Run the scripted 2-wave OMP eval review pipeline (delivery-tester + delivery-reviewer + security-reviewer) with per-branch failure isolation
argument-hint: "[base-ref]"
---

# /review-wave

Run a deterministic two-wave review against the current repository change using OMP's Python `eval` tool (`help://eval/agents`) and `~/.omp/agent/teams/feature-delivery/workflows/review_wave.py`.

## Preflight

1. Confirm you are inside a git repository (`git rev-parse --show-toplevel`) and resolve `REPO_ROOT`.
2. Resolve `BASE`: use `$ARGUMENTS` if non-empty; otherwise read `**Base:**` from `PLAN.md` if present, else `git merge-base HEAD main` (falling back to `master`).
3. Record the ref baseline (`git rev-parse HEAD`, `git for-each-ref`, `git write-tree`) and working-tree snapshot per `/deliver`'s Checks section so read-only specialists cannot silently mutate refs or tracked files.
4. Compute `CHANGED` (`git diff --name-only --diff-filter=d BASE -- ':!PLAN.md'` plus untracked files from `git ls-files --others --exclude-standard` excluding `PLAN.md`) and `DELETED` (`git diff --name-only --diff-filter=D BASE -- ':!PLAN.md'`).

## Execution (Python `eval`)

Run one Python `eval` cell that imports `review_wave.py` and dispatches Wave 1 (`delivery-tester`, `delivery-reviewer`, `security-reviewer`) in parallel with `wait(..., raise_errors=False)`, then aggregates Wave 2:

```python
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "review_wave",
    Path.home() / ".omp/agent/teams/feature-delivery/workflows/review_wave.py",
)
assert spec and spec.loader
review_wave = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review_wave)

report = review_wave.run_review_wave(
    base_sha=BASE,
    changed_files=CHANGED,
    deleted_files=DELETED,
    repo_root=REPO_ROOT,
    spawn_agent=agent,
    wait_handles=wait,
)
report
```

## Post-wave checks & report

1. Re-run the ref check and tree check against the preflight baseline.
2. Present `report["verdict"]` (`approve`, `changes_requested`, or `degraded`):
   - List `report["blockers"]` first (`delivery-reviewer` `blocker` + `security-reviewer` `critical`/`high`).
   - List any `report["check_failures"]` from `delivery-tester`.
   - List any isolated branch failures in `report["errors"]` and retry only the failed branch if `verdict == "degraded"`.
   - Summarize remaining `major`/`minor`/`nit` findings from `report["findings"]`.
