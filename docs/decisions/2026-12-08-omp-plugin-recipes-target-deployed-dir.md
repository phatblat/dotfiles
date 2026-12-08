# Target deployed ~/.omp/plugins in OMP plugin recipes

## Issue

`just install-bun-deps`, `just omp-plugins-reinstall`, `just omp-plugins-update` (`.config/just/omp.just`), and `just clean-deps` (`.config/just/clean.just`) run `bun` inside the repository checkout's `.omp/plugins` directory (`{{ justfile_directory() }}/.omp/plugins`), a layout left over from when `~` was the repository root. OMP loads plugins from `~/.omp/plugins/node_modules`, so `bun install`, `bun update`, and `rm -rf node_modules` in the checkout never updated or cleaned the deployed plugin tree.

Gaps found and revised during verification:

- `.omp/plugins/package.json` is now at `"pi-continual-harness": "^0.25.0"` (bumped in `e777c50`, past `^0.20.0`), and `e438649`/`277729f` added `omp plugin install "$spec" --force` to `omp-plugins-update`, which moved `~/.omp/plugins/node_modules` to `0.25.0`. However, `bun update`, `omp-plugins-reinstall`, `install-bun-deps`, and `clean-deps` still target the checkout directory.
- `omp` atomically rewrites `~/.omp/plugins/omp-plugins.lock.json`, unlinking the `mise dot` symlink and replacing it with a regular `0600` file (`0.25.0`). Because `.omp/plugins/omp-plugins.lock.json` was deployed with `mode = "symlink"` instead of `COPY_CLASS`, the tracked lockfile stayed frozen at `0.18.0` and the replaced symlink blocks `mise dot apply`.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `mise dot` deploys `~/.omp/plugins/package.json` as a symlink to `~/dev/dotfiles/.omp/plugins/package.json`.
- `scripts/home_spec.py`'s `COPY_CLASS` is the established mechanism for app-rewritten JSON files (used by `.claude.json`, `.gemini/config/config.json`, etc.) and pairs with `scripts/home-capture.py`.
- Tracked JSON files must pass `scripts/format-json.py --check` (`hk`'s `json-format` step).

## Argument

Point the bun/OMP plugin recipes at `$HOME/.omp/plugins`, classify `.omp/plugins/omp-plugins.lock.json` in `COPY_CLASS`, and have `omp-plugins-update` / `omp-plugins-reinstall` sync and format the live lockfile back into the checkout. **Chosen.** It aligns the recipes with the directory OMP actually loads, prevents `omp` from breaking `mise dot apply`, and keeps the tracked lockfile reconciled with `package.json`.

Symlink `~/.omp/plugins` as a whole directory into the checkout. **Rejected**: `mise dot` manages tracked files, not untracked directories, and `node_modules` / `bun.lock` are machine-local state that stays out of the checkout.

## Architectural Decision

1. Add `".omp/plugins/omp-plugins.lock.json"` to `COPY_CLASS` in `scripts/home_spec.py` and regenerate `.config/mise/conf.d/dotfiles.toml` via `just home-spec`.
2. Update `install-bun-deps`, `omp-plugins-reinstall`, and `omp-plugins-update` in `.config/just/omp.just` to run `bun` in `"$HOME/.omp/plugins"` (and `"$HOME/$dir"` for `bun_manifest_dirs`), and update `clean-deps` in `.config/just/clean.just` to remove `"$HOME/$dir/node_modules"` (plus any legacy checkout copy when checkout differs from `$HOME`).
3. After `omp-plugins-update` and `omp-plugins-reinstall` finish, copy `"$HOME/.omp/plugins/omp-plugins.lock.json"` back into `{{ justfile_directory() }}/.omp/plugins/omp-plugins.lock.json` (when the two paths differ and the live lockfile exists) and normalize it with `scripts/format-json.py`.
4. Reconcile `.omp/plugins/omp-plugins.lock.json` to the current `0.25.0` lock state matching `.omp/plugins/package.json`.

## Positions

- **Keep `omp-plugins.lock.json` as a symlink and force-relink after every `omp` run.** Rejected: `omp` atomically replaces it on every plugin mutation, so symlink drift recurs whenever `omp` is invoked directly outside `just`.
- **Symlink the entire `~/.omp/plugins/` directory into the checkout.** Rejected: mixes ignored machine-local `node_modules` into the git checkout and breaks worktree isolation.
