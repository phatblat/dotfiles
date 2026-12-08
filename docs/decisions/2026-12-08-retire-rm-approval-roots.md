# Retire glob-based rm approval roots

## Issue

This decision extends [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md).

During [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md), thirteen hand-written `/tmp`-only glob rules lived in `~/.omp/agent/config.yml` so `rm` under `/tmp` would not prompt, and a follow-up `[approval.rm]` table rendered by `scripts/harness_policy.py` was queued so `just harness-perms-apply` would not overwrite them and OpenCode/Claude could share them.

Gaps found and revised during verification:

- The thirteen hand-written `/tmp` glob rules in `.omp/agent/config.yml` were removed on 2026-10-24/25 (`b1777a4`, `e973fdf`). `.omp/agent/config.yml` now carries `tools.approvalMode: yolo` and only two `sudo` deny rules (`bash_rules("omp")` renders `deny_prefix` only).
- `ness`'s `[shell]` bash-AST classifier (`.config/ness/policy.toml` `scratch_dirs = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders"]` and `[shell.path_writers]` `rm = "all"`) already allows `rm` under scratch directories without prompting on OMP while still prompting elsewhere (pinned by guard cases `925`, `931`, `936`, `943`, and `963`).
- `bash_rules("claude")` has no runtime caller (`.claude/settings.json` uses `defaultMode: "auto"` with no `rm` rule), and `bash_rules("opencode")` has no runtime caller until proposed [2026-11-26-port-opencode-adapter-to-plugin-v2](./2026-11-26-port-opencode-adapter-to-plugin-v2.md) lands.
- `Approval` in `phatblat/ness` (`src/policy_file.rs`) uses `#[serde(deny_unknown_fields)]`, so adding `[approval.rm]` would require a `ness` engine release for zero active runtime consumers.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- `ness`'s `[shell].scratch_dirs` AST evaluation is strictly stronger and cleaner than per-harness glob approximations (it inspects parsed argv paths rather than shell text globs).
- The `ness` guard's `[commands.dangerous]` `rm -rf` protections remain unchanged.
- Any future OpenCode `rm` approval refinement belongs with or after [2026-11-26-port-opencode-adapter-to-plugin-v2](./2026-11-26-port-opencode-adapter-to-plugin-v2.md).

## Argument

Retire the glob-based `[approval.rm]` backlog item without adding an `[approval.rm]` table to `.config/ness/policy.toml` or `scripts/harness_policy.py`, and record an erratum on [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md). **Chosen.** The primary problem on OMP is already solved more safely by `ness`'s `[shell]` AST classifier, and building a three-matcher glob renderer for zero active callers is dead complexity.

Add `[approval.rm]` to `phatblat/ness` and `scripts/harness_policy.py`. **Rejected**: requires engine, policy, and control-plane renderer changes for a mechanism OMP no longer uses and neither Claude nor OpenCode currently consumes.

## Architectural Decision

1. Do not add `[approval.rm]` to `.config/ness/policy.toml`, `phatblat/ness`, or `scripts/harness_policy.py`.
2. Rely on `ness`'s `[shell].scratch_dirs` and `[shell.path_writers].rm` for scratch-directory `rm` approvals on harnesses backed by the `ness` shell classifier.
3. Append an erratum to [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md) noting that the thirteen hand-written `/tmp` rules in `~/.omp/agent/config.yml` were superseded by `[shell].scratch_dirs` and that this decision retires the deferred `[approval.rm]` work.

## Positions

- **Implement `[approval.rm]` across OMP, Claude, and OpenCode.** Rejected: superseded by AST classification on OMP and has zero active callers on Claude or OpenCode.
- **Implement `[approval.rm]` for OpenCode alone.** Rejected for now: OpenCode's V1 plugin does not load on 2.x yet; revisit only if needed after [2026-11-26-port-opencode-adapter-to-plugin-v2](./2026-11-26-port-opencode-adapter-to-plugin-v2.md) ships.

## References

- [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md) — deferred `[approval.rm]` and recorded the earlier `/tmp` glob rules in Consequences
- [2026-11-26-port-opencode-adapter-to-plugin-v2](./2026-11-26-port-opencode-adapter-to-plugin-v2.md) — pending OpenCode V2 plugin port and `bash_rules("opencode")` wiring

## Errata

- 2026-12-08: Three factual corrections to the Issue section (the decision is unchanged): (1) OMP currently disables `hook:pre:harness-guard:harness-guard.ts` via `disabledExtensions` in `.omp/agent/config.yml` and all four profiles (since `b47ea03`), so `[shell].scratch_dirs` prompting applies when `harness-guard.ts` is re-enabled rather than at runtime today; (2) case `943` pins `ln -s` (`guarded`), not `rm` — the cases pinning `rm` scratch-dir behavior are `925`, `931`, `932`, `936`, `937`, and `963`; (3) the thirteen hand-written `/tmp` glob rules first moved into `scripts/harness_policy.py` in `ff824a3` (dropping the two `rm -rf`/`rm -fr` allows) before `b1777a4` and `e973fdf` removed them from `harness_policy.py` and the OMP configs.
