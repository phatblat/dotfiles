---
description: Run the scripted 2-wave OMP eval review pipeline (delivery-tester + delivery-reviewer + security-reviewer) with per-branch failure isolation
argument-hint: "[base-ref]"
---

# /review-wave

Run a deterministic two-wave review against the current repository change using OMP's Python `eval` tool (`help://eval/agents`) and `~/.omp/agent/teams/feature-delivery/workflows/review_wave.py`.

## Preflight

1. Confirm you are inside a git repository (`git rev-parse --show-toplevel`) and resolve `REPO_ROOT`.
2. Resolve `BASE`:
   - Use `$ARGUMENTS` if non-empty.
   - Otherwise, if `PLAN.md` carries a `**Base:** <sha>` header and `git merge-base --is-ancestor <sha> HEAD` succeeds, use `<sha>`.
   - Otherwise resolve the default branch from `git symbolic-ref --short refs/remotes/origin/HEAD` (strip `origin/`, falling back to `main`, then `master`) and compute `git merge-base HEAD <default-branch>`.
3. Record the ref baseline (`git rev-parse HEAD`, `git for-each-ref --format='%(objectname) %(refname)'`, `git write-tree`) and working-tree snapshot (tracked diff hash, untracked file hashes, `git ls-files --others --exclude-standard`, `SNAP=$(git stash create)`) per `/deliver`'s Checks section so read-only specialists cannot silently mutate refs or tracked files.
4. Compute `CHANGED` (`git diff --name-only --diff-filter=d BASE -- ':!PLAN.md'` plus untracked files from `git ls-files --others --exclude-standard` excluding `PLAN.md`) and `DELETED` (`git diff --name-only --diff-filter=D BASE -- ':!PLAN.md'`).

> Note: Because `delivery-tester` runs concurrently with `delivery-reviewer` in the same working tree, any untracked build/cache artifacts produced by check commands during the wave are excluded from preflight `CHANGED`; after the wave, report and clean those newly created tester artifacts per `/deliver`'s tree-check rules.

## Execution (Python `eval`)

Run one Python `eval` cell that binds the preflight values, imports `review_wave.py`, dispatches Wave 1 (`delivery-tester`, `delivery-reviewer`, `security-reviewer`) concurrently with per-branch failure isolation, and runs Wave 2 aggregation:

```python
import importlib.util
from pathlib import Path

REPO_ROOT = "<resolved repo root>"
BASE = "<resolved base sha>"
CHANGED = ["<changed or untracked repo-relative paths>"]
DELETED = ["<deleted repo-relative paths>"]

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

1. **Ref check:** recompute `HEAD`, `git for-each-ref`, and `git write-tree`; any difference stops the run immediately and reports the drift.
2. **Tree check:** compare against the preflight snapshot. Untracked paths plausibly created by `delivery-tester` check commands (caches, build output, coverage reports) are named and deleted if absent from the preflight list; any tracked-file change or unexpected untracked change pauses and asks the human to revert (`git restore --source=$SNAP --worktree -- ...`), keep, or stop.
3. Present `report["verdict"]` (`approve`, `changes_requested`, or `degraded`):
   - List `report["blockers"]` first (`delivery-reviewer` `blocker` + `security-reviewer` `critical`/`high`).
   - List any `report["check_failures"]` from `delivery-tester`.
   - Whenever `report["errors"]` is non-empty (regardless of whether `verdict` is `"degraded"` or `"changes_requested"`), report each failed branch and retry only the failed branch once before stopping.
   - Summarize remaining `major`/`minor`/`nit` findings from `report["findings"]`.
