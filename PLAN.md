# Plan: 2026-12-20-add-a-review-loop-skill

Decision: [docs/decisions/2026-12-20-add-a-review-loop-skill.md](docs/decisions/2026-12-20-add-a-review-loop-skill.md)

## Steps

- [x] Propose the decision record
- [x] Drop daily-note recording from review posting
- [x] Extract shared launcher code into `scripts/pr_launcher.py`
- [x] Add the `review-loop` skill
- [x] Add `scripts/review-loop.py` and the nushell function
- [ ] Run one live loop and open the pull request
- [ ] Before merge: `decision: accept`, then delete this file with `plan: done`

## Verification

`bats tests/review-loop.bats tests/review-pr.bats tests/agent-harnesses.bats` with `HOME` remapped to the worktree, `just typecheck-python`, `just harness-check`, `just home-spec-check`, `just lint`, and one live `review-loop --max-rounds 1` run.

## Status

Skill, launcher, and shared code are implemented and reviewed. Remaining: one live `review-loop --max-rounds 1` run, then `decision: accept` and `plan: done` before merge.
