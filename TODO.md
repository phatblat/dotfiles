# Todo

- Session: ce135081-8316-4f2f-9cc2-a390019d2bb5
- Synced: 2026-12-13T14:23:00Z
- Plan: `PLAN.md`

## Steps

- [x] Verify safety stop conditions, claim `chore/remove-crush-harness-support` in `~/.worktrees/dev-dotfiles/chore/remove-crush-harness-support`, and push tracking branch
- [x] Propose and accept `docs/decisions/2026-12-13-remove-crush-harness-support.md`
- [x] Write `PLAN.md` and cache `TODO.md`
- [x] Apply non-control-plane harness, registry, guard-case, and shim-test removals
- [x] Apply non-control-plane config, CI, ignore, skill, living-doc, decision-errata, and backlog removals
- [x] Stage and validate control-plane proposal bundle under `~/.local/state/ness/proposals/remove-crush/`
- [x] Run Human Checkpoint A (`phatblat/ness` `v0.5.2` release + worktree control-plane apply + `just generate`)
- [ ] Pass PR review and CI, clear `PLAN.md` and `TODO.md` (+ refresh `just home-spec`), merge, and run Human Checkpoint B (`$HOME` symlink prune + `ness policy apply`)

## Notes

- PR `#668` (`fix/crush-skills-note-version`) merged into `origin/main` at `1db7873` (`2026-12-13T13:19:29Z`) before this branch was created, eliminating the anticipated merge conflict on Crush files.
- Local gates passed (`just lint`, `just typecheck-python`, `just check-spelling`, `just harness-check`, `just agentlink-check`, `just home-spec-check`, `just test` 693/693, `NESS_REQUIRE_INSTALLED=1 bats tests/agent-harnesses.bats tests/ness-shims.bats` 33/33, and `ness hook --harness crush` rejection smoke check). `just agy-plugins-check` shows zero `shared-agent-harness` adapter drift; three bundled Antigravity plugins in live `$HOME` (`chrome-devtools-plugin`, `data-agent-kit-plugin`, `structural-biology`) upgraded outside this branch, so `.agents/harness/agy-plugins.lock.json` is intentionally left untouched.
- When deleting `TODO.md` at closeout (`todo: clear`), note that `.config/mise/conf.d/dotfiles.toml` currently tracks `[dotfiles."~/TODO.md"]` from `just generate` because `scripts/home_spec.py` lists `PLAN.md` in `REPO_ONLY` (`L60`) without `TODO.md`.
