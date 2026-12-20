# Plan: 2026-12-20-add-a-review-loop-skill

Decision: [docs/decisions/2026-12-20-add-a-review-loop-skill.md](docs/decisions/2026-12-20-add-a-review-loop-skill.md)

## Steps

- [ ] Propose the decision record
- [ ] Drop daily-note recording from review posting
- [ ] Extract shared launcher code into `scripts/pr_launcher.py`
- [ ] Add the `review-loop` skill
- [ ] Add `scripts/review-loop.py` and the nushell function
- [ ] Run one live loop and open the pull request
- [ ] Before merge: `decision: accept`, then delete this file with `plan: done`

## Verification

`bats tests/review-loop.bats tests/review-pr.bats tests/agent-harnesses.bats` with `HOME` remapped to the worktree, `just typecheck-python`, `just harness-check`, `just home-spec-check`, `just lint`, and one live `review-loop --max-rounds 1` run.

## Status

Not started.
