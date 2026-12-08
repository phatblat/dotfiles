# Reconcile gh-stack and git-stack submit guidance

## Issue

The vendored `gh-stack` skill (`.agents/skills/gh-stack/SKILL.md`) is model-invocable across all harnesses after finding L28 removed its `agents/openai.yaml` sidecar, while the house `git-stack` skill stays explicit-only in Codex and Claude Code. `gh-stack/SKILL.md` repeatedly prescribes `gh stack submit --auto`, whereas `git-stack/SKILL.md` explicitly forbids `gh stack submit` because it auto-generates PR titles and bodies in violation of the repo's `pr-style` conventions. A model auto-loading `gh-stack` alone can therefore be led to run `gh stack submit`.

Gaps found and revised during verification:

- Post-PR `#640` (`4f95ee9`), Antigravity discovers `.agents/skills` natively and ignores `agents/openai.yaml`, so Antigravity already loads both `gh-stack` and `git-stack` the same way OMP does. Restoring `agents/openai.yaml` would not protect OMP or Antigravity.
- `gh-stack/SKILL.md` references `gh stack submit` beyond the lines originally cited (`:57`, `:59`, `:67`, `:149-150`, `:234`, `:511`, `:519-554`, `:794`).
- `.agents/skills/optimize-harness/references/harness-map.md:227` links directly to the backlog item and needs updating.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `gh-stack` stays model-invocable per the 2026-11-26 audit decision (finding L28).
- `git-stack` (`~/.agents/skills/git-stack/SKILL.md`) and `pr-style` (`~/.agents/skills/pr-style/SKILL.md`) own PR creation and formatting conventions.
- Editing `.agents/skills/gh-stack/SKILL.md` introduces a small local override on a vendored skill (`.agents/.skill-lock.json`); re-vendoring from `github/gh-stack` must re-apply the override.

## Argument

Add a prominent local house-override callout to `.agents/skills/gh-stack/SKILL.md` forbidding `gh stack submit` and pointing to `git-stack` / `pr-style`, and annotate the `submit` sections inline so no snippet leads a model to run `gh stack submit`. **Chosen.** It keeps `gh-stack` model-invocable across every harness and closes the conflict in OMP and Antigravity as well as Claude and Codex.

Restore `agents/openai.yaml` with `allow_implicit_invocation: false` on `gh-stack`. **Rejected**: reverts finding L28 and leaves OMP and Antigravity unprotected because neither honors `openai.yaml`.

## Architectural Decision

1. Keep `.agents/skills/gh-stack` model-invocable (no `agents/openai.yaml` sidecar).
2. Add a `## Local override (pr-style)` section near the top of `.agents/skills/gh-stack/SKILL.md` forbidding `gh stack submit` and directing agents to use `gh stack push` plus `pr-create` / `git-stack` (`~/.agents/skills/git-stack/SKILL.md`, `~/.agents/skills/pr-style/SKILL.md`), and update the inline rule/quick-reference/workflow/command-reference entries (`:57`, `:67`, `:149-150`, `:233-234`, `:511`, `:519-529`) so they enforce the same rule.
3. Update `.agents/skills/optimize-harness/references/harness-map.md:227` to replace the deleted backlog link with the local override resolution.

## Positions

- **Make `gh-stack` explicit-only again via `agents/openai.yaml`.** Rejected: reverses L28 and fails to protect OMP or Antigravity.
- **Delete `gh-stack` and fold its reference into `git-stack`.** Rejected: duplicates 790 lines of upstream CLI documentation and loses trigger-based discovery for stack navigation/rebase commands.
