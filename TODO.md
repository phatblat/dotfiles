# Todo

- Session: Antigravity (2f259c0c-f56b-401e-85c5-d6facafe547b)
- Synced: 2026-12-25T19:42:00Z
- Plan: `none`

## Steps

- [x] Pass 1: Stale (F9 `decide-codex-and-antigravity-permission-rule-generation` partly stale)
- [x] Pass 2: Duplicates (F1 `verify-opencode-execute-before-guard-blocks-at-runtime` vs `verify-opencode-v2-guard-hook-fires`)
- [x] Pass 3: Inconsistencies and risks (F9 Antigravity gate; `map-antigravity-effort-intent` touches `[control_plane]`)
- [x] Pass 4: Dependencies (F2 `Related:` links for `sync-casper-models.py` items)
- [x] Pass 5: Splits (F3 split 42-cell p0 research item by domain)
- [x] Pass 6: Priority (F4 assigned High/Medium/Low across all 13 items)
- [x] Pass 7: Priority inversion (0 inversions verified)
- [x] Pass 8: Size and threshold (F5 sized 11 items / 19 pts; 8 ready / 14 pts)
- [x] Pass 9: Owner-only work (F6a opencode auth, F6b casper billing probe)
- [x] Pass 10: Queue readiness (0 -> 8 ready items / 14 pts; 12 proposed decisions awaiting review)
- [x] Pass 11: Unfiled work (F7 filed `exclude-todo-md-from-home-spec`)
- [x] Pass 12: Scope fit (all items fit Charter goals)
- [x] Pass 13: Claim drift (F8 `205` -> `202` unknown cells; F9 Antigravity `permissions.rules` `absent`)
- [x] Pass 14: Hygiene (all 13 items pass skeleton & validator)
- [x] Round 0: Owner answered "No change"
- [x] Round 1: Q1 (PRs #700/#701 merged), Q2=A, Q3=A, Q4=A
- [x] Round 2: Q5=A, Q6a=A, Q7=A, Q8=A, Q9=A
- [x] Read-back confirmation
- [x] F1: Merge opencode guard items (`b7e0ba8`)
- [x] F9: Narrow Codex permissions item (`1d7bd61`)
- [x] F3 + F8: Split p0 capability research & fix `205 -> 202` claim drift (`19c5096`)
- [x] F6a: Split OpenCode auth owner action (`3e15a2c`)
- [x] F6b: Split Casper billing owner action (`7cce1a5`)
- [x] F2: Link related Casper model items (`3371c3f`)
- [x] F4 + F5: Set priorities, sizes, and gates (`2419e48`)
- [x] F7: File `exclude-todo-md-from-home-spec` (`583ebe7`)
- [ ] Gates and pull request
- [ ] Close (await owner's "merge" before `todo: clear`)

## Notes

- Rebased `feat/extended-backlog-schema` (`48d5357`) and `docs/groom-backlog-2026-12-25` onto `origin/main` (`92d2285`).
- Before grooming: 8 items, 0 sized / 0 ready pts. After grooming: 13 items (2 unsized owner actions, 11 sized / 19 pts, 8 ready / 14 pts, 0 invalid, 0 priority inversions).
