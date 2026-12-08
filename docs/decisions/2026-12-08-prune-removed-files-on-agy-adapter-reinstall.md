# Prune removed files when reinstalling the Antigravity adapter

## Issue

`agy plugin install` copies the generated Antigravity adapter (`.agents/harness/adapters/antigravity`) over `~/.gemini/config/plugins/shared-agent-harness` without removing files or directories that were deleted from the adapter. Any removed skill, agent wrapper, or directory lingers in the installed plugin copy.

Gaps found and revised during verification:

- PR `#640` (`4f95ee9`) removed all 33 skill wrappers from `.agents/harness/adapters/antigravity/skills/` (`agy-plugins.lock.json` now records `"skills": 0`), so the bug now affects any removed adapter file or directory (such as removed agents or the empty `skills/` directory left behind on disk).
- Live `diff -rq .agents/harness/adapters/antigravity ~/.gemini/config/plugins/shared-agent-harness` currently reports both a leftover empty `skills/` directory and a drifted `scripts/harness-guard.sh`.
- `tree_sha256()` in `scripts/agy-plugins.py` only hashes regular files (`p.is_file()`), so `adapter_drift()` misses leftover empty directories.
- Comments in `scripts/agy-plugins.py` and `.config/just/agents.just` inaccurately describe `agy plugin install` as idempotent.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `scripts/agy-plugins.py` is agent-editable (not in `[control_plane]`).
- `.agents/harness/agy-plugins.lock.json` records `tree_sha256` over file contents and ignores `.DS_Store` (`TreeSha256Tests.test_ds_store_is_ignored_at_any_depth`).
- Reinstalling must preserve the plugin's `enabled` state in `~/.gemini/config/config.json` and must not wipe an existing installation if `agy plugin install` fails.

## Argument

Run `agy plugin install <ADAPTER>` and, on exit 0, prune every file, symlink, and directory inside `~/.gemini/config/plugins/shared-agent-harness` whose relative path does not exist in `.agents/harness/adapters/antigravity`, while extending `adapter_drift()` to also flag extra directories. **Chosen.** It leaves the existing installation intact if `agy plugin install` fails, preserves `enabled` state in `config.json` without touching it, works identically on fresh installs and upgrades, and guarantees `diff -rq` prints nothing afterwards.

Run `agy plugin uninstall shared-agent-harness` before `agy plugin install`. **Rejected**: leaves the plugin uninstalled if `install` fails midway, needs special handling for fresh installs where the plugin is absent, and risks resetting `enabled` in `config.json`.

## Architectural Decision

1. Add `prune_stale(adapter: Path, installed: Path) -> list[Path]` in `scripts/agy-plugins.py` that removes any file, symlink, or directory in `installed` whose relative path does not exist with matching kind in `adapter`.
2. Call `prune_stale(ADAPTER, PLUGINS_DIR / ADAPTER_PLUGIN)` from `cmd_install()` whenever `agy plugin install` exits 0 and the installed directory exists.
3. Extend `adapter_drift()` in `scripts/agy-plugins.py` to flag extra empty directories present in `installed` but absent from `ADAPTER` (without breaking `.DS_Store` handling in `tree_sha256()`).
4. Correct the inaccurate idempotency comments in `scripts/agy-plugins.py` and `.config/just/agents.just`.
5. Add unit tests in `tests/test_agy_plugins.py` covering stale file pruning, stale empty directory pruning, no-op when `install` fails, and `adapter_drift()` catching an extra empty directory.

## Positions

- **`agy plugin uninstall` before `install`.** Rejected: non-atomic on install failure and can reset `enabled` state in `config.json`.
- **Change `tree_sha256()` to hash all directories unconditionally.** Rejected: conflicts with existing `.DS_Store`-only directory handling in `TreeSha256Tests` and unnecessarily churns lockfile hashes.
