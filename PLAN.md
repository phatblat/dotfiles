# Plan: Retire the boris skill

Decision: [2026-12-08-retire-boris-skill](docs/decisions/2026-12-08-retire-boris-skill.md)

## Steps

1. Delete `.agents/skills/boris/`.
2. Remove `boris` from `tests/agent-harnesses.bats`, update stale comments in `scripts/harness_skills.py` and `.agents/scripts/skills-check.py`, and remove unused `compiled-by` from `EXTRA_ALLOWED`.
3. Run `just harness-generate` and `just home-spec` to prune generated `boris` entries (`.claude/skills/boris/SKILL.md`, `.agents/harness/generated-paths.json`, `.config/mise/conf.d/dotfiles.toml`).
4. Remove `docs/backlog/restore-or-retire-the-boris-skill.md`, verify (`bats tests/agent-harnesses.bats`, `bats tests/home-spec.bats`, `just home-spec-check`, `just lint`), open draft PR, review, clear `PLAN.md`, and merge.
