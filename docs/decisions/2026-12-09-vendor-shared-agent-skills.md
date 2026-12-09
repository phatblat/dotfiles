# Vendor shared agent skills inside the dotfiles checkout

## Issue

This decision supersedes [2026-09-11-exclude-out-of-repo-skills](./2026-09-11-exclude-out-of-repo-skills.md) for the five external skills currently symlinked into `.agents/skills/` and `.claude/skills/`.

Five tracked symlinks under `.agents/skills/` and five matching symlinks under `.claude/skills/` (`authoring-skills`, `recording-changes`, `semantic-versioning`, and `setup-phatblat-skills` from `phatblat/skills`, plus `conventional-docs` from `phatblat/conventional-docs`) point at relative `../../dev/agents/...` targets. Those targets resolve from `$HOME/.agents/skills/` after deployment, but break inside the repository checkout (`~/dev/dotfiles/.agents/skills/`) and in CI clones. Harnesses that scan the project-relative `.agents/skills/` root (Antigravity, Crush) see five broken symlinks inside the checkout, and `scripts/home_spec.py` must maintain a ten-entry `OUT_OF_REPO` exception table while `scripts/agent-harnesses.py` skips adapter generation for all five skills.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- Upstream source repositories are clean checkouts: `phatblat/skills` at `80a00d01553671be12df4e0ceeb92eabb5a373a7` and `phatblat/conventional-docs` at `4ad6d2f55411ddf5877e6e4fe7a04b6a739096ad`.
- Bytecode caches (`__pycache__/`, `*.pyc`) and VCS/OS metadata (`.git*`, `.DS_Store`) must not be vendored.
- `discover_skills()` in `scripts/harness_skills.py` retains its out-of-repo symlink exclusion guard so any future external symlink remains deterministic across local checkouts and CI.
- `setup-phatblat-skills` carries `agents/openai.yaml` with `allow_implicit_invocation: false`, so once vendored it joins `procedural_skills` in `tests/agent-harnesses.bats` and its generated `.claude/skills/setup-phatblat-skills/SKILL.md` pointer carries `disable-model-invocation: true`.

## Argument

Replace the ten external symlinks under `.agents/skills/` and `.claude/skills/` with vendored copies of the five skills under `.agents/skills/`, clear their entries from `OUT_OF_REPO` in `scripts/home_spec.py`, and let `just harness-generate` emit `.claude/skills/<name>/SKILL.md` pointers cleanly. **Chosen.** Every skill resolves identically from both `$HOME/.agents/skills/` and the repository checkout (and in CI), eliminates broken project-relative symlinks for Antigravity and Crush, removes all ten `OUT_OF_REPO` deployment exceptions, and brings all five skills under standard adapter generation.

Switch the symlinks to absolute `/Users/phatblat/dev/agents/...` targets. **Rejected**: hardcodes a single user's home path, still breaks in CI and on any machine without sibling checkouts, and keeps the five skills excluded from adapter generation.

## Architectural Decision

1. Supersede [2026-09-11-exclude-out-of-repo-skills](./2026-09-11-exclude-out-of-repo-skills.md) for the five external skills (retaining `discover_skills()`'s safety guard for any future out-of-repo symlinks) and append a reciprocal `## References` + `## Errata` pointer to that record.
2. Delete the five symlinks in `.agents/skills/` and the five symlinks in `.claude/skills/` (`authoring-skills`, `conventional-docs`, `recording-changes`, `semantic-versioning`, `setup-phatblat-skills`), and vendor the five skill trees into `.agents/skills/<name>/` (excluding `__pycache__/`, `*.pyc`, `.DS_Store`, and `.git*`), recording the upstream source commits in this decision:
   - `phatblat/skills` (`authoring-skills`, `recording-changes`, `semantic-versioning`, `setup-phatblat-skills`): `80a00d01553671be12df4e0ceeb92eabb5a373a7`
   - `phatblat/conventional-docs` (`conventional-docs`): `4ad6d2f55411ddf5877e6e4fe7a04b6a739096ad`
3. Remove the ten vendored entries from `OUT_OF_REPO` in `scripts/home_spec.py`.
4. Regenerate `.claude/skills/<name>/SKILL.md`, `.agents/harness/generated-paths.json`, and `.config/mise/conf.d/dotfiles.toml` via `just harness-generate` and `just home-spec`.
5. Update `tests/agent-harnesses.bats` (`procedural_skills` to include `setup-phatblat-skills`) and verify zero broken symlinks exist under `.agents/skills/` and `.claude/skills/`.

## Consequences

- Every entry in `.agents/skills/` and `.claude/skills/` resolves inside the repository checkout, in `$HOME`, and in CI.
- `just harness-generate` emits no `skipped (source outside repo)` warnings and manages `.claude/skills/` pointers for all five skills automatically.
- Updating one of the five upstream skills requires re-vendoring the updated files into `.agents/skills/<name>/`.

## Positions

- **Keep external symlinks with absolute paths.** Rejected: still broken in CI and machine-specific.
- **Keep relative `../../dev/agents/...` symlinks and accept broken project-root discovery.** Rejected: breaks Antigravity and Crush project-relative skill scanning inside the checkout.

## References

- [2026-09-11-exclude-out-of-repo-skills](./2026-09-11-exclude-out-of-repo-skills.md) — superseded with respect to these five skills
- [2026-09-07-adopt-conventional-docs](./2026-09-07-adopt-conventional-docs.md) — clause 8's symlink installation of `conventional-docs` is superseded here

## Errata

- 2026-12-09: Rollout note for already-deployed machines — because `mise dot apply` does not prune removed entries, existing `$HOME` checkouts still hold the 10 directory symlinks (`~/.agents/skills/{authoring-skills,conventional-docs,recording-changes,semantic-versioning,setup-phatblat-skills}` and their `~/.claude/skills/*` twins) pointing into `~/dev/agents/`. Unlink those 10 symlinks before running `just home-apply` (never run `mise dot apply --force` while they exist, or `mise` will follow them into `~/dev/agents/`).
