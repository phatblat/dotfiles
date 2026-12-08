# Plan: 2026-12-08-omp-plugin-recipes-target-deployed-dir

Decision: [docs/decisions/2026-12-08-omp-plugin-recipes-target-deployed-dir.md](docs/decisions/2026-12-08-omp-plugin-recipes-target-deployed-dir.md)

## Steps

- [ ] Add `".omp/plugins/omp-plugins.lock.json"` to `COPY_CLASS` in `scripts/home_spec.py`.
- [ ] Update `install-bun-deps`, `omp-plugins-reinstall`, and `omp-plugins-update` in `.config/just/omp.just` to target `$HOME/.omp/plugins` and sync/format `omp-plugins.lock.json` back into the checkout.
- [ ] Update `clean-deps` in `.config/just/clean.just` to clean `$HOME/$dir/node_modules` (and any legacy checkout copy).
- [ ] Reconcile `.omp/plugins/omp-plugins.lock.json` to `0.25.0` matching `.omp/plugins/package.json`.
- [ ] Regenerate `.config/mise/conf.d/dotfiles.toml` via `just home-spec`.
- [ ] Add tests in `tests/home-spec.bats` (and `tests/omp-plugins.bats` for recipe target & lockfile sync).
- [ ] Delete `docs/backlog/make-the-omp-plugin-recipes-update-the-deployed-plugins.md`.

## Verification

- `just lint`
- `just typecheck-python`
- `just home-spec-check`
- `bats tests/home-spec.bats tests/omp-plugins.bats`

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/make-the-omp-plugin-recipes-update-the-deployed-plugins`.
