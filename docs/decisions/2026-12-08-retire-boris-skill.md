# Retire the boris skill

## Issue

`.agents/skills/boris/SKILL.md` (34 KB) was imported in `1a61743` as Claude Code guidance with product names mechanically substituted to `.Codex` paths and `Codex --agent=` flags. The 2026-11-26 harness audit found zero reads or invocations across 901 OMP sessions over 30 days and added an `agents/openai.yaml` sidecar to hide it from Codex and the Claude wrapper. Because Antigravity, OMP, OpenCode, Pi, and Crush discover `~/.agents/skills` natively without honoring `agents/openai.yaml`, those harnesses still load the stale, broken guidance.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- The repository's own `AGENTS.md` and dedicated skills (`git-worktree`, `brainstorm`, `writing-plans`) already cover the active workflow guidance that overlaps with `boris`.
- Historical records under `docs/superpowers/` and `docs/flywheel/` are immutable logs and must remain untouched.
- `.agents/scripts/skills-check.py` `EXTRA_ALLOWED` must retain frontmatter keys (`author`, `date`, `source`) still used by other active skills.

## Argument

Delete `.agents/skills/boris/` completely and clean up its generated wrapper, test entry, and stale references. **Chosen.** Rewriting a 34 KB third-party blog compilation for seven harnesses creates ongoing maintenance drag for content with zero usage over a 30-day audit window, and retiring it immediately eliminates broken `.Codex` instructions across every native skill-discovery harness.

Rewrite `.agents/skills/boris/SKILL.md` to cover all harnesses accurately. **Rejected**: high authoring and maintenance cost for zero observed session usage.

## Architectural Decision

1. Delete `.agents/skills/boris/` (`SKILL.md` and `agents/openai.yaml`) and its orphaned generated wrapper `.claude/skills/boris/SKILL.md`.
2. Remove `boris` from `procedural_skills` in `tests/agent-harnesses.bats`.
3. Clean up stale `boris` comments in `scripts/harness_skills.py` and `.agents/scripts/skills-check.py`, dropping unused `compiled-by` from `EXTRA_ALLOWED` while retaining `author`, `date`, and `source`.
4. Regenerate `.agents/harness/generated-paths.json` and `.config/mise/conf.d/dotfiles.toml` via `just harness-generate` and `just home-spec`.

## Positions

- **Retire and delete `.agents/skills/boris/`.** Chosen.
- **Restore and rewrite `.agents/skills/boris/SKILL.md` for current harnesses.** Rejected due to zero observed usage and overlap with active skills.

## Consequences

- `.agents/skills/boris/` and `.claude/skills/boris/SKILL.md` are removed from the repository, harness manifest, and deploy spec.
- `tests/agent-harnesses.bats`, `scripts/harness_skills.py`, and `.agents/scripts/skills-check.py` no longer carry dead `boris` references.
- Historical records under `docs/superpowers/` and `docs/flywheel/` remain untouched.
