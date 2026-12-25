# Todo

- Session: Antigravity (2f259c0c-f56b-401e-85c5-d6facafe547b)
- Synced: 2026-12-25T14:43:00Z
- Plan: `none`

## Steps

- [x] Pass 1: Stale (0 stale items)
- [x] Pass 2: Duplicates (F1: cross-PR duplicate in draft PR #701)
- [x] Pass 3: Inconsistencies and risks (0 contradictions; control-plane boundaries respected)
- [x] Pass 4: Dependencies (F2: Related notes for sync-casper-models items)
- [x] Pass 5: Splits (F3: split 42-cell p0 research item by domain)
- [x] Pass 6: Priority (F4: all 5 items currently Unprioritized)
- [x] Pass 7: Priority inversion (none yet; re-check after Round 0 & F4)
- [x] Pass 8: Size and threshold (F5: 0/5 items sized or decision-gated)
- [x] Pass 9: Owner-only work (F6: opencode auth & casper billing probe gates)
- [x] Pass 10: Queue readiness (0/5 sized, 0 ready pts; 12 proposed decisions awaiting review)
- [x] Pass 11: Unfiled work (F7: harness open items, flywheel actions, home_spec.py excluding PLAN.md/TODO.md)
- [x] Pass 12: Scope fit (all 5 fit Charter goals)
- [x] Pass 13: Claim drift (F8: 205 -> 202 unknown cells in research-p0-unknown-harness-capabilities)
- [x] Pass 14: Hygiene (all 5 items have valid skeleton and observable outcomes)
- [x] Round 0: Owner answered "No change" — re-ran Passes 6 & 7 (initial priority recommendations unchanged; no inversions yet)
- [ ] Round 1 (frontier: merges, splits, dependencies — Q1/F1, Q2/F3, Q3/F6b, Q4/F2)
- [ ] Round 2 (priority, size, decision gate, opencode owner-action — F4, F5, F6a)
- [ ] Round 3 (unfiled work — F7; read-back confirmation)
- [ ] F1: Resolve cross-PR duplicate `verify-opencode-v2-guard-hook-fires` vs PR #701
- [ ] F2: Add `Related:` notes between `sync-casper-models.py` items
- [ ] F3: Split `research-p0-unknown-harness-capabilities` into 4 domain items
- [ ] F4: Set `Priority:` on all items (after Round 0)
- [ ] F5: Set `Size:` and `Decision:` on actionable items
- [ ] F6: Split owner-only auth/billing actions into unsized `After:` blockers
- [ ] F7: Decide which unfiled items (harness open items, flywheel follow-ups, `home_spec.py` ephemeral exclude) to file
- [ ] F8: Fix claim drift (`205` -> `202` unknown cells in `research-p0-unknown-harness-capabilities`) [auto-fix, Pass 13]
- [ ] Apply resolved findings
- [ ] Gates and pull request

## Notes

- Stacked on `feat/extended-backlog-schema` (`238edf2`, branched from `thursday` `ac14a7a`).
- No prior `docs/groom-backlog-*` merge on `origin/main`; Pass 11 window is the last 30 days (since 2026-11-25).
- Read-only item: `verify-opencode-v2-guard-hook-fires` (modified in open PR #700 `thursday`; edit only with explicit owner approval).
- Open draft PR #701 (`feat/remove-harness-weekly-audit`) adds `verify-opencode-execute-before-guard-blocks-at-runtime` (duplicate of `verify-opencode-v2-guard-hook-fires`), `decide-codex-and-antigravity-permission-rule-generation` (Antigravity half already resolved by `2026-12-24-accept-ness-as-the-only-antigravity-gate`), and `map-antigravity-effort-intent`.
- 12 non-accepted decisions in `docs/decisions/`: `2026-12-25-adopt-extended-backlog-schema-and-grooming`, `2026-12-16-relocate-codex-source-root`, and 10 `2026-12-20-*` repo-fleet standards proposals.
