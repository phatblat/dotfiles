# Todo

- Session: ce135081-8316-4f2f-9cc2-a390019d2bb5
- Synced: 2026-12-13T13:38:30Z
- Plan: `PLAN.md`

## Steps

- [x] Verify safety stop conditions, claim `chore/remove-crush-harness-support` in `~/.worktrees/dev-dotfiles/chore/remove-crush-harness-support`, and push tracking branch
- [x] Propose and accept `docs/decisions/2026-12-13-remove-crush-harness-support.md`
- [x] Write `PLAN.md` and cache `TODO.md`
- [ ] Apply non-control-plane harness, registry, guard-case, and shim-test removals
- [ ] Apply non-control-plane config, CI, ignore, skill, living-doc, decision-errata, and backlog removals
- [ ] Stage and validate control-plane proposal bundle under `~/.local/state/ness/proposals/remove-crush/`
- [ ] Run Human Checkpoint A (`phatblat/ness` `v0.5.2` release + worktree control-plane apply + `just generate`)
- [ ] Pass `just check`, clear `PLAN.md` and `TODO.md`, open PR, merge, and run Human Checkpoint B (`$HOME` symlink prune + `ness policy apply`)

## Notes

- PR `#668` (`fix/crush-skills-note-version`) merged into `origin/main` at `1db7873` (`2026-12-13T13:19:29Z`) before this branch was created, eliminating the anticipated merge conflict on Crush files.
- `scripts/home_spec.py` lists `PLAN.md` in `REPO_ONLY` (`L60`) while `TODO.md` is not in `REPO_ONLY`; `todo: sync` commits use `HK_SKIP_STEPS=generate` (`hk.pkl:44`) to remain single-artifact, and `todo: clear` before final `home-spec` check (or adding `"TODO.md"` to `REPO_ONLY`) avoids a stale `[dotfiles."~/TODO.md"]` entry in `.config/mise/conf.d/dotfiles.toml`.
