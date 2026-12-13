# Extract ness to its own repository

## Issue

This decision is extended by [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md) and [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md).

`crates/ness` is the last Rust crate embedded in this repository (`wt` moved to `phatblat/wt` under [2026-10-12-extract-wt-to-its-own-repository](./2026-10-12-extract-wt-to-its-own-repository.md)). It is the compiled PreToolUse guard every harness hook execs: 6,480 lines of Rust source (`crates/ness/src/*.rs`), a 657-line integration test harness (`crates/ness/tests/corpus.rs`), and 46 shim-conformance cases under `crates/ness/tests/hook_corpus/`. Since [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md) shipped, the policy tables and 216 guard cases already live in dotfiles under `.config/ness/policy.toml` and `.config/ness/cases/`, leaving `crates/ness` as the policy engine and harness hook adapter. Every shim execs `$HOME/.local/bin/ness` by absolute path and fails closed when it is missing: `.claude/hooks/scripts/{bash,write}-guard.sh`, `.codex/hooks/scripts/{bash,write}-guard.sh`, `.config/crush/hooks/harness-guard.sh`, `.agents/harness/adapters/antigravity/scripts/harness-guard.sh`, `.config/opencode/plugins/harness.ts`, `.pi/agent/extensions/harness.ts`, and `.omp/agent/hooks/pre/harness-guard.ts`.

Three things still couple the crate to this repository today:

| Coupling | Where |
|---|---|
| Tests read `.config/ness/policy.toml`, `.config/ness/cases/`, and repo-relative shim scripts via `CARGO_MANIFEST_DIR` + `../..` | `crates/ness/tests/corpus.rs` (`load`, `shim_path`, `run_shim`), `crates/ness/src/policy_file.rs` (`real_policy_compiles`), `crates/ness/src/shell.rs` |
| The guard protects its own source as control plane | `.config/ness/policy.toml` `[control_plane]` includes `/crates/ness/(?!target(?:/|$))` |
| Repository tooling knows the crate's paths | `.graphifyignore` un-ignores `/crates/`; `.config/just/rust.just`, `justfile`, and `.github/workflows/agent-harness-parity.yml` build and test `crates/ness` |

Keeping `crates/ness` in dotfiles costs a Rust toolchain in `just check` and CI (`.github/workflows/agent-harness-parity.yml` installs `rust`, `sccache`, and `llvm-tools` solely to compile and test `ness`), and a new machine cannot use any harness until it compiles Rust because every shim fails closed when `~/.local/bin/ness` is missing.

This decision implements clause 6 of [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md) and amends it in one respect: `safety-policy.json` is deleted rather than regenerated from `ness`, because nothing reads it (see clause 7 below).

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- Prerequisites already landed: [2026-10-12-extract-wt-to-its-own-repository](./2026-10-12-extract-wt-to-its-own-repository.md) shipped `v1.0.1` and proved the 3-target GitHub release pipeline (`aarch64-apple-darwin`, `x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`); [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md) moved policy data and the 216 guard cases to `.config/ness/`; and [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md) removed Cursor and Grok while keeping Antigravity active. The live shim set is 6 shell shims (`claude-bash`, `claude-write`, `codex-bash`, `codex-write`, `crush`, `antigravity`) covered by 46 `hook_corpus` cases, plus the 3 TypeScript adapters (`opencode`, `pi`, `omp`).
- Hook latency: Claude Code hook runs measure about 95 to 113 ms at p50 (`just harness-sessions`). Resolving a binary through a mise shim adds ~100 ms, so the shims must keep executing a real binary at `$HOME/.local/bin/ness` by absolute path.
- `cargo-binstall` (pinned at `1.27.0` in `.config/mise/config.toml`) supports `--git <URL> --version <ver> --install-path ~/.local/bin --no-symlinks --locked` using `[package.metadata.binstall]` in the crate's `Cargo.toml`, skipping crates.io and downloading prebuilt release tarballs (falling back to `cargo install --locked` only when no matching asset exists). `--no-symlinks` installs the binary as a regular file directly at `~/.local/bin/ness`, preserving lexical/canonical `[control_plane]` matching on `~/.local/bin/ness`.
- `ness` keeps `publish = false` and has no `--version` flag; the pinned version in `.config/just/rust.just` is the source of truth.
- `renovate.json` automerges minor and patch updates only for non-`0.x` versions and supports `customManagers` regex rules for non-mise version pins.
- `.agents/harness/hooks/safety-policy.json` is rendered by `render_safety_policy()` in `scripts/agent-harnesses.py` from a stale hardcoded dict. No runtime code reads it: the only references are the generator and `generated-paths.json`. The string `safety-policy` in `.agents/harness/self-improve-policy.json` is an unrelated autonomy category in the `never` list and stays; `contract.json` stays.
- `.gitleaks.toml` already allowlists `^\.config/ness/cases/` and keeps `^crates/ness/tests/corpus/` for historical scans; `.typos.toml` already references `~/.config/ness/policy.toml`.
- Control-plane files (`crates/ness/**`, `.config/ness/policy.toml`, `scripts/agent-harnesses.py`, hook shims, and once added `.config/just/rust.just`) are modified by a human, not an agent.

## Argument

Move `crates/ness` to `phatblat/ness` (local checkout `~/dev/rust/ness`) on the 3-target release pipeline `wt` proved, install and upgrade `~/.local/bin/ness` outside mise via `cargo binstall --git` pinned in `.config/just/rust.just` (adding `.config/just/rust.just` to `[control_plane]` instead of `.config/mise/config.toml`), decouple the crate's tests with local fixture cases so `phatblat/ness` tests standalone while dotfiles tests its own policy corpus and shims, delete dead `safety-policy.json`, and adapt the agent flywheel docs/skills for the split repo. **Chosen.** Managing `ness` with `cargo binstall` gives fast prebuilt binary installs without compiling Rust on every machine or in dotfiles CI, and avoids putting `.config/mise/config.toml` in `[control_plane]`.

Pin `ness` in `.config/mise/config.toml` with a `postinstall` copy to `~/.local/bin/ness`. **Rejected**: any tool in `config.toml` can run arbitrary shell via `postinstall`, which forces all of `.config/mise/config.toml` into `[control_plane]` and blocks agent edits to unrelated tool pins.

Use plain `cargo install --git` with no prebuilt releases. **Rejected**: compiles Rust on every machine bootstrap, upgrade, and dotfiles CI run, leaving the Rust toolchain dependency in place.

Keep `ness` in dotfiles permanently. **Rejected**: fail-closed shims make the Rust toolchain a prerequisite for using any harness on a new machine, and keep Rust compilation in `just check` and dotfiles CI.

Have the shims call `mise x -- ness` or a mise shim so no installed copy needs maintaining. **Rejected**: roughly doubles per-tool-call hook latency on every harness.

## Architectural Decision

1. **Repository and standalone crate tests.** `crates/ness` becomes `phatblat/ness` (local checkout `~/dev/rust/ness`), seeded from `git subtree split --prefix=crates/ness`. `Cargo.toml` gains `license = "MIT"`, `repository = "https://github.com/phatblat/ness"`, and `[package.metadata.binstall]`, and keeps `publish = false`. Resolving `docs/backlog/ness-fixture-cases.md` is part of this work: add crate-local fixture cases under `tests/fixtures/cases/` and decouple `policy_file.rs::real_policy_compiles`, `shell.rs`, and crate integration tests from `../../.config/ness/` so `phatblat/ness` passes `cargo test --locked` standalone on `macos-15`, `ubuntu-24.04`, and `ubuntu-24.04-arm`. `.config/ness/policy.toml` and `.config/ness/cases/` (216 cases) stay in dotfiles.
2. **Versioning and release.** Versions stay `0.x` so every engine bump arrives as a reviewed change rather than automerging. A release workflow in `phatblat/ness` triggers on `v*` tags and builds three targets matching `phatblat/wt`: `aarch64-apple-darwin` (`macos-15`), `x86_64-unknown-linux-gnu` (`ubuntu-24.04`), and `aarch64-unknown-linux-gnu` (`ubuntu-24.04-arm`), uploading `ness-<version>-<target>.tar.gz` (holding `ness` and `LICENSE.md` at the archive root) plus `SHA256SUMS`. `Cargo.toml` configures `cargo-binstall`:

   ```toml
   [package.metadata.binstall]
   pkg-url = "{ repo }/releases/download/v{ version }/{ name }-{ version }-{ target }.tar.gz"
   bin-dir = "{ bin }{ binary-ext }"
   pkg-fmt = "tgz"
   disabled-strategies = ["quick-install"]
   ```

3. **Install and exec path.** `ness` is managed outside mise via `.config/just/rust.just`, which pins `ness_version := "<version>"`. `just ness-install` installs `~/.local/bin/ness` with `cargo binstall --git https://github.com/phatblat/ness --version {{ ness_version }} --install-path ~/.local/bin --no-symlinks --locked --no-confirm ness` (using prebuilt release tarballs when available, falling back to `cargo install --locked` otherwise) and then runs the dotfiles shim and policy verification. Every shim keeps executing `$HOME/.local/bin/ness` by absolute path and failing closed with remedy text `just ness-install`. `ness-build`, `ness-test`, and `ness-check-installed` (the Cargo build/test recipes) are removed from `.config/just/rust.just`.
4. **Tests split by ownership.** `phatblat/ness` tests the engine: unit tests, fixture-policy/fixture-case guard tests, and `ness hook` native stdin/stdout tests with no shim scripts or dotfiles layout dependency. Dotfiles tests its policy and shims: the 46 `hook_corpus` cases move to `tests/fixtures/ness/hook_corpus/`, and a dotfiles test suite (run by `just check` and CI) verifies `.config/ness/policy.toml` + `.config/ness/cases/` (`ness policy check` under a temp `$HOME` with an applied policy), all 46 shim-conformance cases, fail-closed behavior without `ness`, main-branch `cwd` forwarding, and reshaped claude/codex corpus parity against `~/.local/bin/ness`. The `ness` CI job in `.github/workflows/agent-harness-parity.yml` fetches the pinned `ness-<version>-<target>.tar.gz` from `phatblat/ness` GitHub Releases (verifying `SHA256SUMS`) and runs the dotfiles test suite with no Rust toolchain or `sccache`.
5. **Control plane.** As a precondition before removing `crates/ness`, add `[control_plane]` entries in `.config/ness/policy.toml` (each pinned by a `9xx` case in `.config/ness/cases/`) for `~/dev/rust/ness` (excluding `target/`) and `.config/just/rust.just`, and only then remove `/crates/ness/(?!target(?:/|$))` (updating cases `900`–`902` and `904` to match). `.config/ness/policy.toml`, `.local/state/ness/applied.json`, and `.local/bin/ness` are already protected. `.config/mise/config.toml` stays out of `[control_plane]`.
6. **Toolchain leaves `check`.** With `crates/ness` gone, `install-rust-deps` is no longer a dependency of `just check` or dotfiles CI. `.config/just/rust.just` keeps toolchain maintenance (`install-rust-deps`, `update-rust`, `clean-rust`) alongside `ness-install`, `ness-policy-check`, and `upgrade-ness`. `.graphifyignore` drops `!/crates/`. `.gitleaks.toml` keeps `^crates/ness/tests/corpus/` for full-history scans.
7. **`safety-policy.json` is deleted.** `render_safety_policy()`, `.agents/harness/hooks/safety-policy.json`, and its `generated-paths.json` entry are removed. The `safety-policy` autonomy category in `.agents/harness/self-improve-policy.json` and `.agents/harness/hooks/contract.json` stay untouched.
8. **Agent flywheel adaptation.** Update `docs/flywheel.md`, `.agents/skills/optimize-harness/SKILL.md`, and `.agents/skills/optimize-harness/references/harness-map.md` to split Apply by ownership: policy findings stay in dotfiles via `~/.local/state/ness/proposals/<slug>/policy.toml` + `.config/ness/cases/` + `ness policy check`/`apply`, while engine findings target `~/dev/rust/ness` (`phatblat/ness`) and reach dotfiles through a `v0.x.y` tag, a `ness_version` bump in `.config/just/rust.just`, and `just ness-install`.
9. **Renovate and urgent bumps.** Add a `customManagers` regex rule in `renovate.json` tracking `ness_version` in `.config/just/rust.just` against `github-releases` for `phatblat/ness` (grouped under `phatblat tools` with `0 days` cooldown and `at any time` schedule; never automerged because `0.x`). An `upgrade-ness` recipe in `.config/just/rust.just` bumps `ness_version` and runs `just ness-install` for urgent fixes that cannot wait for Renovate.

## Consequences

- Dotfiles CI and `just check` no longer require `rustup`, `cargo`, `llvm-tools`, or `sccache`.
- `.config/mise/config.toml` remains agent-editable; `.config/just/rust.just` joins `[control_plane]` so only a human can change the `ness` version pin or install command.
- Any unapplied control-plane patch targeting `crates/ness/` (such as `~/.local/state/flywheel/dotfiles/patches/ness-write-path-read-and-tools.patch`) should be applied by a human before `git subtree split`, or rebased onto `~/dev/rust/ness` after extraction.
- `docs/backlog/ness-fixture-cases.md` is deleted in the PR that completes clause 1.

## Positions

- **Pin `ness` in `.config/mise/config.toml` with a `postinstall` copy.** Rejected: forces all of `.config/mise/config.toml` into `[control_plane]` because any tool's `postinstall` runs arbitrary shell outside the guard.
- **Install with plain `cargo install --git` only.** Rejected: compiles from source on every machine and CI run instead of using prebuilt release binaries.
- **Promote to `1.0.0` like `wt` so bumps automerge.** Rejected: this is the safety guard engine; every version bump should land via human review.
- **Keep the hook-corpus tests in `phatblat/ness` and clone dotfiles in CI.** Rejected: couples the guard's CI to this repository's layout and tests files it does not own.
- **Have `ness` emit `safety-policy.json` as the parity decision said.** Rejected: nothing reads the file, so emitting it from either place is work with no consumer.
- **Resolve the binary through `PATH` like `wt`.** Rejected: harness hook processes do not run `mise activate`, and the absolute path makes the fail-closed check unambiguous.
- **A separate policy repository, independent of the engine.** Not chosen now: personal policy stays in dotfiles per [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md).

## References

- [2026-10-12-extract-wt-to-its-own-repository](./2026-10-12-extract-wt-to-its-own-repository.md) — proved the 3-target release workflow reused here
- [2026-10-17-ness-policy-as-data](./2026-10-17-ness-policy-as-data.md) — moved policy tables and guard cases to `.config/ness/`
- [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md) — finalized the active shim set with Antigravity retained

## Errata

- 2026-12-13: Extended by [2026-12-13-remove-crush-harness-support](./2026-12-13-remove-crush-harness-support.md), which retires the crush hook adapter and shim.
