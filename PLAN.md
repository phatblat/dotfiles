# Plan: 2026-12-08-reconcile-gh-stack-and-git-stack-submit-guidance

Decision: [docs/decisions/2026-12-08-reconcile-gh-stack-and-git-stack-submit-guidance.md](docs/decisions/2026-12-08-reconcile-gh-stack-and-git-stack-submit-guidance.md)

## Steps

- [ ] Add a `## Local override (pr-style)` section to `.agents/skills/gh-stack/SKILL.md` forbidding `gh stack submit` and pointing to `git-stack` / `pr-style`.
- [ ] Update inline `gh stack submit` rules, quick-reference rows, workflow snippet, and command reference in `.agents/skills/gh-stack/SKILL.md` so no snippet leads a model to run `gh stack submit`.
- [ ] Update `.agents/skills/optimize-harness/references/harness-map.md:227` to replace the backlog reference.
- [ ] Delete `docs/backlog/reconcile-gh-stack-and-git-stack-submit-guidance.md`.
- [ ] Verify with `just lint`, `HOME="$PWD" just harness-check`, and `bats tests/agent-harnesses.bats`.

## Verification

- `just lint`
- `HOME="$PWD" just harness-check`
- `bats tests/agent-harnesses.bats`

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/reconcile-gh-stack-and-git-stack-submit-guidance`.
