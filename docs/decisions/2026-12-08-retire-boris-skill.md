# Retire the boris skill

Status: Proposed
Date: 2026-12-08

## Issue

`.agents/skills/boris/SKILL.md` (34 KB) was imported in `1a61743` as Claude Code guidance with product names mechanically substituted to `.Codex` paths and `Codex --agent=` flags. The 2026-11-26 harness audit found zero reads or invocations across 901 OMP sessions over 30 days and added an `agents/openai.yaml` sidecar to hide it from Codex and the Claude wrapper. Because Antigravity, OMP, Pi, and Crush discover `.agents/skills` natively without honoring `agents/openai.yaml`, those harnesses still load the stale, broken guidance.

## Decision

Delete `.agents/skills/boris/` completely rather than rewriting it:

1. Remove `.agents/skills/boris/` (`SKILL.md` and `agents/openai.yaml`).
2. Remove `boris` from `procedural_skills` in `tests/agent-harnesses.bats`.
3. Clean up stale `boris` references in `scripts/harness_skills.py` and `.agents/scripts/skills-check.py` (removing unused `compiled-by` from `EXTRA_ALLOWED` while keeping `author`, `date`, and `source` still used by other skills).
4. Regenerate harness adapters and the deploy spec (`just harness-generate`, `just home-spec`) so `.claude/skills/boris/SKILL.md`, `.agents/harness/generated-paths.json`, and `.config/mise/conf.d/dotfiles.toml` drop all `boris` entries.

## Rationale

Rewriting a 34 KB third-party blog compilation for seven harnesses would create ongoing maintenance drag for content that had zero usage over a 30-day audit window and duplicates guidance already covered by `AGENTS.md` and dedicated skills (`git-worktree`, `brainstorm`, `writing-plans`). Retiring it eliminates broken `.Codex` instructions across every native skill-discovery harness.

## Consequences

- `.agents/skills/boris/` and its generated `.claude/skills/boris/SKILL.md` wrapper are removed from the repository and deploy spec.
- `tests/agent-harnesses.bats`, `scripts/harness_skills.py`, and `.agents/scripts/skills-check.py` no longer carry dead `boris` references.
- Historical records under `docs/superpowers/` and `docs/flywheel/` remain untouched.
