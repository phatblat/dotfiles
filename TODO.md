# Todo

- Session: Antigravity (2f259c0c-f56b-401e-85c5-d6facafe547b)
- Synced: 2026-12-25T19:32:00Z
- Plan: `none`

## Steps

- [x] Pass 1: Stale (re-checked after PR #700/#701 merge: F9 `decide-codex-and-antigravity-permission-rule-generation` partly stale)
- [x] Pass 2: Duplicates (F1: live duplicate `verify-opencode-execute-before-guard-blocks-at-runtime` vs `verify-opencode-v2-guard-hook-fires`)
- [x] Pass 3: Inconsistencies and risks (F9 Antigravity gate conflict; `map-antigravity-effort-intent` touches `[control_plane]`)
- [x] Pass 4: Dependencies (F2: Related notes for sync-casper-models items)
- [x] Pass 5: Splits (F3: split 42-cell p0 research item by domain)
- [x] Pass 6: Priority (F4: all 8 items currently Unprioritized)
- [x] Pass 7: Priority inversion (none; verified 0 inversions against Q8 table)
- [x] Pass 8: Size and threshold (F5: 0/8 items sized or decision-gated)
- [x] Pass 9: Owner-only work (F6a opencode auth, F6b casper billing probe)
- [x] Pass 10: Queue readiness (0/8 sized, 0 ready pts; 12 proposed decisions awaiting review)
- [x] Pass 11: Unfiled work (F7: `home_spec.py` excluding `TODO.md`, flywheel follow-ups)
- [x] Pass 12: Scope fit (all 8 fit Charter goals)
- [x] Pass 13: Claim drift (F8: `205` -> `202` unknown cells; F9 Antigravity `permissions.rules` now `absent`)
- [x] Pass 14: Hygiene (all 8 items have valid skeleton and observable outcomes)
- [x] Round 0: Owner answered "No change"
- [x] Round 1: Q1 (PRs #700/#701 merged — rebased onto `origin/main` `92d2285`), Q2 (F3: split into 4 domain items), Q3 (F6b: A — split owner-action billing check), Q4 (F2: A — link `Related:` notes)
- [x] Round 2: Q5=A (merge opencode duplicates), Q6a=A (split opencode auth owner-action), Q7=A (narrow & rename Codex permission item), Q8=A (keep recommended priorities/sizes/decisions), Q9=A (file `exclude-todo-md-from-home-spec`)
- [ ] Read-back confirmation
- [ ] F1: Merge `verify-opencode-execute-before-guard-blocks-at-runtime` into `verify-opencode-v2-guard-hook-fires` [approved: Q5=A]
- [ ] F2: Add `Related:` notes between `sync-casper-models.py` items [approved: Q4=A]
- [ ] F3: Split `research-p0-unknown-harness-capabilities` into 4 domain items [approved: Q2=A]
- [ ] F4: Set `Priority:` on all items [approved: Q8=A]
- [ ] F5: Set `Size:` and `Decision:` on actionable items [approved: Q8=A]
- [ ] F6a: Split `restore-working-opencode-provider-auth` owner-action blocker [approved: Q6a=A]
- [ ] F6b: Split `confirm-casper-cachewrite-billing-for-glm-5-4-and-amazon-ergo` owner-action blocker [approved: Q3=A]
- [ ] F7: File `exclude-todo-md-from-home-spec` (`Medium`, `S`, `Decision: none`) [approved: Q9=A]
- [ ] F8: Fix claim drift (`205` -> `202` unknown cells) [auto-fix, Pass 13; absorbed into F3 split items]
- [ ] F9: Narrow `decide-codex-and-antigravity-permission-rule-generation` to Codex only and rename [approved: Q7=A]
- [ ] Apply resolved findings
- [ ] Gates and pull request

## Notes

- Rebased `feat/extended-backlog-schema` (`48d5357`) and `docs/groom-backlog-2026-12-25` onto `origin/main` (`92d2285`, after PRs #700 and #701 merged).
- Zero open PRs; zero read-only items.
- 8 open backlog items currently on branch (`Unprioritized (8)`).
- 12 non-accepted decisions in `docs/decisions/`: `2026-12-25-adopt-extended-backlog-schema-and-grooming`, `2026-12-16-relocate-codex-source-root`, and 10 `2026-12-20-*` repo-fleet standards proposals.
