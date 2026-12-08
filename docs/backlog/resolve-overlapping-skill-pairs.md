# Resolve overlapping skill pairs

Priority: Medium

## Problem

Seven pairs under `.agents/skills` describe the same job closely enough that a
model choosing between them is guessing. Each pair is a vendored original (mostly
from `obra/superpowers`) beside a later local rewrite that nothing marked as
superseding it:

| Vendored | Local |
| --- | --- |
| `grilling` | `grill-me` |
| `writing-plans` | `write-plan` |
| `executing-plans` | `implement-plan` |
| `requesting-code-review` | `review-pr` |
| `resolve-review-feedback` | `pr-resolve-review-feedback` |
| `handoff` | `paseo-handoff` |
| `gh-stack` | `git-stack` (see [reconcile-gh-stack-and-git-stack-submit-guidance](./reconcile-gh-stack-and-git-stack-submit-guidance.md)) |

The pair names are also referenced from `AGENTS.md`, `.agents/harness/commands/`
(`git/stack.md`, `pr/resolve-review-feedback.md`), the generated
`.agents/harness/generated-paths.json`, `.config/opencode/commands/`, and other
skills under `.agents/skills/`, so a deletion has to follow the references and
rerun `just harness-generate`.

## Outcome

Each pair has one surviving skill: the other is deleted, or the two are merged
under one name. No description in `.agents/skills` matches the same trigger as
another. References in `AGENTS.md`, `.claude/CLAUDE.md`, and other skills point
at the survivor. The deprecated-but-present option is excluded: a description
that still exists is still a candidate.

Ordered before the vendored tier is classified under
[2026-12-08-track-every-skill-source-in-the-skills-lock-file](../decisions/2026-12-08-track-every-skill-source-in-the-skills-lock-file.md),
so a skill that loses its pair is deleted rather than installed.
