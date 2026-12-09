# Plan: 2026-12-09-vendor-shared-agent-skills

**Decision:** [2026-12-09-vendor-shared-agent-skills](docs/decisions/2026-12-09-vendor-shared-agent-skills.md)

## Tasks

- [ ] Remove the 5 symlinks under `.agents/skills/` and 5 symlinks under `.claude/skills/`, and vendor the 5 clean upstream skill trees into `.agents/skills/` (excluding `__pycache__/`, `*.pyc`, `.DS_Store`, `.git*`).
- [ ] Append `## References` and `## Errata` to `docs/decisions/2026-09-11-exclude-out-of-repo-skills.md`.
- [ ] Clear the 10 vendored entries from `OUT_OF_REPO` in `scripts/home_spec.py`.
- [ ] Run `just harness-generate` and `just home-spec`, update `tests/agent-harnesses.bats` (`procedural_skills` + `setup-phatblat-skills`), and delete `docs/backlog/make-shared-skill-symlinks-resolve-inside-the-checkout.md`.

## Verification

- `HOME="$WT" bats tests/agent-harnesses.bats`
- `bats tests/home-spec.bats tests/python-scripts.bats`
- `just home-spec-check`
- `just typecheck-python`
- `just lint`
- Zero broken symlinks under `.agents/skills/` and `.claude/skills/`

## Status

In progress.
