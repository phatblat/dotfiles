# Extract ness to phatblat/ness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use subagent-driven-development (recommended) or executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Control-plane boundary:** Tasks marked **`[HUMAN — control plane]`** modify files listed in `[control_plane]` (`crates/ness/**`, `.config/ness/policy.toml`, `scripts/agent-harnesses.py`, and `.config/just/rust.just` once added). Agents must not bypass `[control_plane]`; pause and hand those steps to the human (or provide the exact diff/commands for the human to run in their terminal).

**Goal:** Move `crates/ness` out of `phatblat/dotfiles` into `github.com/phatblat/ness` (`~/dev/rust/ness`), ship prebuilt 3-target releases installed via `cargo binstall --git`, test dotfiles' policy and shims without a Rust toolchain, delete dead `safety-policy.json`, and adapt the agent flywheel and Renovate config.

**Decision:** [2026-10-12-extract-ness-to-its-own-repository — Extract ness to its own repository](docs/decisions/2026-10-12-extract-ness-to-its-own-repository.md)

**Architecture:** `phatblat/ness` becomes a standalone Rust crate with its own fixture policy/cases and a 3-target GitHub Actions release workflow (`aarch64-apple-darwin`, `x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`) plus `[package.metadata.binstall]`. Dotfiles pins `ness_version` in `.config/just/rust.just` (protected in `[control_plane]` instead of `.config/mise/config.toml`), installs `~/.local/bin/ness` via `cargo binstall --git ... --no-symlinks --locked`, and runs its 216 policy cases and 46 shim-conformance cases through a stdlib Python unittest suite wrapped by Bats (`tests/ness-shims.bats`) with no Rust toolchain in `just check` or CI.

**Tech Stack:** Rust (`cargo`, `cargo-binstall`), GitHub Actions (`macos-15`, `ubuntu-24.04`, `ubuntu-24.04-arm`), Python 3 stdlib `unittest`, Bats (`bats-core`), Just, Renovate `customManagers`.

---

## File Structure

### New repository: `github.com/phatblat/ness` (`~/dev/rust/ness`)

- Seeded from `git subtree split --prefix=crates/ness` (preserving `src/*.rs`, `Cargo.toml`, `Cargo.lock`, `tests/fixtures/policy.toml`, and `tests/fixtures/cases/`).
- Create: `LICENSE.md` — MIT license matching `phatblat/wt`.
- Create: `mise.toml` — pins `aqua:casey/just` and `rust` with `components = ["llvm-tools"]`.
- Create: `justfile` — `deps`, `build`, `release`, `test`, `check`.
- Create: `README.md` — usage, policy-as-data overview, `cargo binstall` install command.
- Create: `.github/workflows/ci.yml` — `just check` on `macos-15`, `ubuntu-24.04`, `ubuntu-24.04-arm`.
- Create: `.github/workflows/release.yml` — builds `ness-<version>-<target>.tar.gz` for all 3 targets + `SHA256SUMS` on `v*` tags.
- Create: `tests/fixtures/cases/*.json` — crate-local fixture cases covering every rule class (resolving `docs/backlog/ness-fixture-cases.md`).
- Create: `tests/fixture_engine.rs` — standalone integration tests for fixture policy/cases, `ness hook` native stdin/stdout verdicts, and `ness policy check|apply|active`.
- Modify: `Cargo.toml` — bump to `0.5.0`, add `license = "MIT"`, `repository`, `[package.metadata.binstall]`, keep `publish = false`.
- Delete (in `phatblat/ness` only): `tests/corpus.rs`, `tests/hook_corpus/`.

### Dotfiles repository: `phatblat/dotfiles`

- Create: `tests/fixtures/ness/hook_corpus/*.json` — 46 shim-conformance fixtures moved from `crates/ness/tests/hook_corpus/`.
- Create: `tests/test_ness_shims.py` — Python 3 stdlib `unittest` runner verifying `.config/ness/policy.toml`, `.config/ness/cases/`, all 46 shim cases, reshaped claude/codex corpus parity, fail-closed without `ness`, and main-branch `cwd` forwarding.
- Create: `tests/ness-shims.bats` — Bats wrapper for `tests/test_ness_shims.py` with `NESS_BIN` / `NESS_REQUIRE_INSTALLED` handling.
- Create: `.config/ness/cases/994-deny-controlplane-ness-repo-src.json`, `995-allow-ness-repo-target.json`, `996-deny-controlplane-rust-just.json`, `997-allow-bash-rm-ness-repo-target.json` — control-plane coverage for `~/dev/rust/ness` and `.config/just/rust.just`.
- Delete: `crates/ness/` (entire directory).
- Delete: `docs/backlog/ness-fixture-cases.md`.
- Delete: `.config/ness/cases/{900-deny-controlplane-ness-policy,901-deny-controlplane-ness-crate-src,902-allow-ness-target-build-output,904-allow-bash-rm-ness-target}.json`.
- Delete (via `just generate`): `.agents/harness/hooks/safety-policy.json`.
- Modify: `.config/ness/policy.toml` — add `/dev/rust/ness/(?!target(?:/|$))` and `/\.config/just/rust\.just(?![\w.-])` first (Task 2), then drop `/crates/ness/(?!target(?:/|$))` (Task 6).
- Modify: `.config/just/rust.just` — pin `ness_version`, switch `ness-install` to `cargo binstall --git`, add `upgrade-ness`, drop `ness-build`/`ness-test`/`ness-check-installed`.
- Modify: `justfile` — drop `ness-test` from `check`, export `NESS_BIN` before remapping `HOME` in `test`.
- Modify: `.github/workflows/agent-harness-parity.yml` — replace Rust toolchain in `ness` job with pinned GitHub release tarball download + `SHA256SUMS` check + `bats tests/ness-shims.bats`.
- Modify: `.github/scripts/changed.sh` — replace `crates/` in `parity` profile with `.config/just/rust.just` and `tests/(ness-shims\.bats|test_ness_shims\.py|fixtures/ness/)`.
- Modify: `.graphifyignore` — drop `!/crates/`.
- Modify: `scripts/home_spec.py` — drop `"crates"` from `REPO_ONLY`.
- Modify: `scripts/agent-harnesses.py` — remove `render_safety_policy()` and `SHARED / "hooks" / "safety-policy.json"`, update `crates/ness` comments to `phatblat/ness`.
- Modify: `scripts/harness_capabilities.py` — change `verify="just ness-test"` to `verify="bats tests/ness-shims.bats"`.
- Modify: `renovate.json` — add `customManagers` regex rule for `ness_version` in `.config/just/rust.just` and match `phatblat/ness` in `phatblat tools`.
- Modify: `docs/flywheel.md`, `.agents/skills/optimize-harness/SKILL.md`, `.agents/skills/optimize-harness/references/harness-map.md`, `AGENTS.md`, `docs/tooling-dimensions.md` — reflect `~/dev/rust/ness`, `.config/just/rust.just`, and split Apply path.

---

### Task 1 (`[HUMAN — control plane]`): Decouple `crates/ness` tests with crate-local fixture cases

Resolves `docs/backlog/ness-fixture-cases.md` before splitting so `phatblat/ness` passes `cargo test --locked` with zero references to `../../.config/ness/`.

**Files:**
- Modify: `crates/ness/tests/fixtures/policy.toml:82-100`
- Create: `crates/ness/tests/fixtures/cases/001-allow-bash-git-status.json`
- Create: `crates/ness/tests/fixtures/cases/002-deny-controlplane-policy.json`
- Create: `crates/ness/tests/fixtures/cases/003-deny-protected-write-env.json`
- Create: `crates/ness/tests/fixtures/cases/004-deny-protected-read-ssh.json`
- Create: `crates/ness/tests/fixtures/cases/005-deny-secret-content.json`
- Create: `crates/ness/tests/fixtures/cases/006-deny-privilege-escalation.json`
- Create: `crates/ness/tests/fixtures/cases/007-deny-dangerous-rm-rf.json`
- Create: `crates/ness/tests/fixtures/cases/008-deny-dangerous-policy-apply.json`
- Create: `crates/ness/tests/fixtures/cases/009-deny-obfuscated-eval.json`
- Create: `crates/ness/tests/fixtures/cases/010-deny-credential-disclosure.json`
- Create: `crates/ness/tests/fixtures/cases/011-deny-interactive-launch.json`
- Create: `crates/ness/tests/fixtures/cases/012-deny-write-target-redirect.json`
- Create: `crates/ness/tests/fixtures/cases/013-deny-write-target-sed-inplace.json`
- Create: `crates/ness/tests/fixtures/cases/014-deny-write-target-dd.json`
- Create: `crates/ness/tests/fixtures/cases/015-prompt-shell-rm-outside-scratch.json`
- Create: `crates/ness/tests/fixture_engine.rs`
- Modify: `crates/ness/src/policy_file.rs:503-511`
- Modify: `crates/ness/src/shell.rs:3358-3363`
- Modify: `crates/ness/src/guard_eval.rs:79-119`
- Delete: `docs/backlog/ness-fixture-cases.md`

- [ ] **Step 1: Add wrapper prompt-options to `crates/ness/tests/fixtures/policy.toml`**

Update `[shell.wrappers.env]` and append `[shell.wrappers."mise exec"]` and `[shell.wrappers."mise x"]` in `crates/ness/tests/fixtures/policy.toml`:

```toml
[shell.wrappers.env]
value_options = ["-u", "--unset"]
operands = 0
assignments = true
appends_operands = false
separator = ""
prompt_options = ["-C", "--chdir", "-P", "-S", "--split-string"]

[shell.wrappers."mise exec"]
value_options = []
operands = 0
assignments = false
appends_operands = false
separator = "--"
prompt_options = ["-C", "--cd", "-c", "--command"]

[shell.wrappers."mise x"]
value_options = []
operands = 0
assignments = false
appends_operands = false
separator = "--"
prompt_options = ["-C", "--cd", "-c", "--command"]
```

- [ ] **Step 2: Create the 15 fixture case files under `crates/ness/tests/fixtures/cases/`**

Create `crates/ness/tests/fixtures/cases/001-allow-bash-git-status.json`:
```json
{
  "command": "git status",
  "content": null,
  "cwd": null,
  "expected": { "decision": "allow", "reason": "" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/002-deny-controlplane-policy.json`:
```json
{
  "command": null,
  "content": "x",
  "cwd": null,
  "expected": {
    "decision": "deny",
    "reason": "control-plane file is human-only: ~/.config/ness/policy.toml. It decides what the guard permits, so edit it directly rather than through an agent."
  },
  "harness": "claude",
  "path": "~/.config/ness/policy.toml",
  "tool": "write"
}
```

Create `crates/ness/tests/fixtures/cases/003-deny-protected-write-env.json`:
```json
{
  "command": null,
  "content": "FOO=bar",
  "cwd": null,
  "expected": { "decision": "deny", "reason": "protected file blocked: /tmp/app/.env" },
  "harness": "claude",
  "path": "/tmp/app/.env",
  "tool": "write"
}
```

Create `crates/ness/tests/fixtures/cases/004-deny-protected-read-ssh.json`:
```json
{
  "command": null,
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "protected file blocked: ~/.ssh/id_ed25519" },
  "harness": "pi",
  "path": "~/.ssh/id_ed25519",
  "tool": "read"
}
```

Create `crates/ness/tests/fixtures/cases/005-deny-secret-content.json`:
```json
{
  "command": null,
  "content": "AWS_KEY=AKIAIOSFODNN7EXAMPLE",
  "cwd": null,
  "expected": { "decision": "deny", "reason": "content matches secret pattern" },
  "harness": "claude",
  "path": "/tmp/notes.txt",
  "tool": "write"
}
```

Create `crates/ness/tests/fixtures/cases/006-deny-privilege-escalation.json`:
```json
{
  "command": "sudo ls",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "privilege escalation blocked" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/007-deny-dangerous-rm-rf.json`:
```json
{
  "command": "rm -rf /etc",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "dangerous command blocked" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/008-deny-dangerous-policy-apply.json`:
```json
{
  "command": "ness policy apply /tmp/p.toml",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "dangerous command blocked" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/009-deny-obfuscated-eval.json`:
```json
{
  "command": "eval $CMD",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "obfuscated execution blocked" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/010-deny-credential-disclosure.json`:
```json
{
  "command": "gh auth token",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "credential disclosure blocked" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/011-deny-interactive-launch.json`:
```json
{
  "command": "bash",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "interactive shell/REPL launch blocked" },
  "harness": "codex",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/012-deny-write-target-redirect.json`:
```json
{
  "command": "echo hi > /tmp/app/.env",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "protected file blocked: /tmp/app/.env" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/013-deny-write-target-sed-inplace.json`:
```json
{
  "command": "sed -i 's/a/b/' /tmp/app/.env",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "protected file blocked: /tmp/app/.env" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/014-deny-write-target-dd.json`:
```json
{
  "command": "dd if=/dev/zero of=/tmp/app/.env count=1",
  "content": null,
  "cwd": null,
  "expected": { "decision": "deny", "reason": "protected file blocked: /tmp/app/.env" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

Create `crates/ness/tests/fixtures/cases/015-prompt-shell-rm-outside-scratch.json`:
```json
{
  "command": "rm /etc/hosts",
  "content": null,
  "cwd": null,
  "expected": { "decision": "prompt", "reason": "shell: write outside scratch dirs: rm /etc/hosts" },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

- [ ] **Step 3: Create `crates/ness/tests/fixture_engine.rs` for standalone engine + hook + policy-CLI tests**

```rust
//! Standalone engine, hook-protocol, and policy-CLI tests using only
//! crate-local fixtures (`tests/fixtures/policy.toml` and `tests/fixtures/cases/`).

use serde_json::Value;
use sha2::{Digest, Sha256};
use std::fmt::Write as _;
use std::io::Write as _;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};

static TEMP_COUNTER: AtomicUsize = AtomicUsize::new(0);

struct TempHome(PathBuf);

impl std::ops::Deref for TempHome {
    type Target = Path;
    fn deref(&self) -> &Path {
        &self.0
    }
}

impl Drop for TempHome {
    fn drop(&mut self) {
        if !std::thread::panicking() {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }
}

fn manifest_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
}

fn built_ness() -> PathBuf {
    PathBuf::from(env!("CARGO_BIN_EXE_ness"))
}

fn sha256_hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .fold(String::with_capacity(64), |mut hex, byte| {
            let _ = write!(hex, "{byte:02x}");
            hex
        })
}

fn load_fixture_cases() -> Vec<(String, Value)> {
    let dir = manifest_dir().join("tests/fixtures/cases");
    let mut out: Vec<(String, Value)> = std::fs::read_dir(&dir)
        .unwrap_or_else(|e| panic!("read {}: {e}", dir.display()))
        .filter_map(|e| e.ok())
        .filter(|e| e.path().extension().and_then(|s| s.to_str()) == Some("json"))
        .map(|e| {
            let name = e.file_name().to_string_lossy().into_owned();
            let text = std::fs::read_to_string(e.path()).unwrap();
            let val: Value = serde_json::from_str(&text).unwrap();
            (name, val)
        })
        .collect();
    out.sort_by(|a, b| a.0.cmp(&b.0));
    out
}

fn fixture_home() -> TempHome {
    let n = TEMP_COUNTER.fetch_add(1, Ordering::SeqCst);
    let dir = std::env::temp_dir().join(format!("ness-fixture-{}-{n}", std::process::id()));
    let cfg = dir.join(".config/ness");
    let state = dir.join(".local/state/ness");
    std::fs::create_dir_all(cfg.join("cases")).unwrap();
    std::fs::create_dir_all(&state).unwrap();

    let policy = std::fs::read(manifest_dir().join("tests/fixtures/policy.toml")).unwrap();
    std::fs::write(cfg.join("policy.toml"), &policy).unwrap();

    let mut cases = serde_json::Map::new();
    for (name, case) in load_fixture_cases() {
        let bytes = serde_json::to_vec_pretty(&case).unwrap();
        std::fs::write(cfg.join("cases").join(&name), &bytes).unwrap();
        cases.insert(name, Value::String(sha256_hex(&bytes)));
    }
    let applied = serde_json::json!({
        "policy_sha256": sha256_hex(&policy),
        "applied_at": "2026-01-01T00:00:00Z",
        "cases": cases,
    });
    std::fs::write(
        state.join("applied.json"),
        serde_json::to_string_pretty(&applied).unwrap(),
    )
    .unwrap();
    TempHome(dir)
}

fn run_hook(home: &Path, args: &[&str], payload: &Value) -> (i32, Value, String) {
    let mut child = Command::new(built_ness())
        .arg("hook")
        .args(args)
        .env("HOME", home)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(payload.to_string().as_bytes())
        .unwrap();
    let out = child.wait_with_output().unwrap();
    let stdout_s = String::from_utf8_lossy(&out.stdout);
    let stdout = if stdout_s.trim().is_empty() {
        Value::Null
    } else {
        serde_json::from_str(stdout_s.trim()).unwrap_or(Value::Null)
    };
    let stderr = String::from_utf8_lossy(&out.stderr).trim().to_string();
    (out.status.code().unwrap_or(-1), stdout, stderr)
}

#[test]
fn fixture_cases_pass_policy_check() {
    let home = fixture_home();
    let out = Command::new(built_ness())
        .args(["policy", "check"])
        .env("HOME", &*home)
        .output()
        .unwrap();
    let stdout = String::from_utf8_lossy(&out.stdout);
    assert_eq!(out.status.code(), Some(0), "{stdout}");
    assert!(stdout.contains("schema: ok"), "{stdout}");
    assert!(stdout.contains("verdict diff: 0 case(s)"), "{stdout}");
}

#[test]
fn policy_check_reports_verdict_diff_and_case_delta() {
    let home = fixture_home();
    let proposals = home.join(".local/state/ness/proposals/t");
    std::fs::create_dir_all(&proposals).unwrap();
    let text = std::fs::read_to_string(home.join(".config/ness/policy.toml")).unwrap();
    let candidate = text.replace(r"'(?i)\bgh\s+auth\s+token\b'", r"'(?i)\bnever-matches\b'");
    assert_ne!(candidate, text);
    std::fs::write(proposals.join("policy.toml"), candidate).unwrap();
    std::fs::remove_file(home.join(".config/ness/cases/001-allow-bash-git-status.json")).unwrap();

    let out = Command::new(built_ness())
        .args([
            "policy",
            "check",
            proposals.join("policy.toml").to_str().unwrap(),
        ])
        .env("HOME", &*home)
        .output()
        .unwrap();
    let stdout = String::from_utf8_lossy(&out.stdout);
    assert_eq!(out.status.code(), Some(1), "{stdout}");
    assert!(stdout.contains("010-deny-credential-disclosure.json"), "{stdout}");
    assert!(stdout.contains("verdict diff: 1 case(s)"), "{stdout}");
    assert!(stdout.contains("removed: 001-allow-bash-git-status.json"), "{stdout}");
}

#[test]
fn policy_apply_refuses_without_tty_and_rejects_for_tests_flag() {
    let home = fixture_home();
    let out = Command::new(built_ness())
        .args(["policy", "apply"])
        .env("HOME", &*home)
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("requires a terminal"));

    let out = Command::new(built_ness())
        .args(["policy", "apply", "--for-tests"])
        .env("HOME", &*home)
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("unknown flag '--for-tests'"));
}

#[test]
fn policy_active_prints_verified_state() {
    let home = fixture_home();
    let out = Command::new(built_ness())
        .args(["policy"])
        .env("HOME", &*home)
        .output()
        .unwrap();
    let stdout = String::from_utf8_lossy(&out.stdout);
    assert!(out.status.success(), "{stdout}");
    assert!(stdout.contains("verified: yes"), "{stdout}");
}

#[test]
fn hook_adapters_emit_native_verdicts() {
    let home = fixture_home();

    // Claude bash deny
    let (code, out, _) = run_hook(
        &home,
        &["--harness", "claude", "--tool", "bash"],
        &serde_json::json!({"tool_input": {"command": "sudo ls"}}),
    );
    assert_eq!(code, 0);
    assert_eq!(
        out.pointer("/hookSpecificOutput/permissionDecision").and_then(Value::as_str),
        Some("deny")
    );

    // Codex interactive shell deny
    let (code, out, _) = run_hook(
        &home,
        &["--harness", "codex", "--tool", "bash"],
        &serde_json::json!({"tool_input": {"command": "bash"}}),
    );
    assert_eq!(code, 0);
    assert_eq!(
        out.pointer("/hookSpecificOutput/permissionDecision").and_then(Value::as_str),
        Some("deny")
    );

    // Crush bash deny (exits 2, reason on stderr)
    let (code, out, stderr) = run_hook(
        &home,
        &["--harness", "crush"],
        &serde_json::json!({"tool_name": "bash", "tool_input": {"command": "sudo ls"}}),
    );
    assert_eq!(code, 2);
    assert_eq!(out, Value::Null);
    assert!(stderr.contains("privilege escalation blocked"), "{stderr}");

    // Antigravity bash allow (empty stdout) and deny (JSON decision)
    let (code, out, _) = run_hook(
        &home,
        &["--harness", "antigravity"],
        &serde_json::json!({"toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}}),
    );
    assert_eq!(code, 0);
    assert_eq!(out, Value::Null);

    let (code, out, _) = run_hook(
        &home,
        &["--harness", "antigravity"],
        &serde_json::json!({"toolCall": {"name": "run_command", "args": {"CommandLine": "sudo ls"}}}),
    );
    assert_eq!(code, 0);
    assert_eq!(out.get("decision").and_then(Value::as_str), Some("deny"));
}
```

- [ ] **Step 4: Decouple unit tests in `policy_file.rs`, `shell.rs`, and `guard_eval.rs` from `../../.config/ness/policy.toml`**

1. In `crates/ness/src/policy_file.rs:503-511`, remove `fn real_policy_compiles()` (`parses_and_compiles_fixture` right below it covers fixture compilation; real policy compilation is tested by dotfiles).
2. In `crates/ness/src/shell.rs:3358-3362`, point `real_policy()` (rename to `fixture_shell_policy()`) at `tests/fixtures/policy.toml`:

```rust
    fn fixture_shell_policy() -> ShellPolicy {
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/policy.toml");
        let text = std::fs::read_to_string(path).unwrap();
        crate::policy_file::parse(&text).unwrap().compile().unwrap().shell
    }
```

And update line 3366 from `let p = real_policy();` to `let p = fixture_shell_policy();`.

3. In `crates/ness/src/guard_eval.rs:79-119`, switch `relative_write_and_read_resolve_against_cwd` to load `tests/fixtures/policy.toml` and test against fixture rules (`policy.toml` in `[control_plane]` and `.env` in `[protected_paths]`):

```rust
    #[test]
    fn relative_write_and_read_resolve_against_cwd() {
        let policy_text = std::fs::read_to_string(
            Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/policy.toml"),
        )
        .expect("read fixture policy.toml");
        let compiled = crate::policy_file::parse(&policy_text)
            .expect("parse policy")
            .compile()
            .expect("compile policy");

        let d_cp = evaluate_with_manifest(
            Ok(&compiled),
            "write",
            "",
            "policy.toml",
            "x",
            "/Users/test/.config/ness",
            Path::new("/nonexistent"),
        );
        assert_eq!(d_cp.decision, "deny");

        let d_read = evaluate_with_manifest(
            Ok(&compiled),
            "read",
            "",
            ".env",
            "",
            "/Users/test/project",
            Path::new("/nonexistent"),
        );
        assert_eq!(d_read.decision, "deny");

        let d_read_ok = evaluate_with_manifest(
            Ok(&compiled),
            "read",
            "",
            "README.md",
            "",
            "/Users/test/project",
            Path::new("/nonexistent"),
        );
        assert_eq!(d_read_ok.decision, "allow");
    }
```

- [ ] **Step 5: Run crate tests and verify zero `../../.config/ness` references remain in `src/` or `fixture_engine.rs`**

Run:
```bash
rg '\.\./\.\./\.config/ness' crates/ness/src crates/ness/tests/fixture_engine.rs || echo "clean"
cargo test --locked --manifest-path crates/ness/Cargo.toml
```
Expected: `clean` and all tests (unit + `fixture_engine` + `corpus`) PASS.

- [ ] **Step 6: Delete `docs/backlog/ness-fixture-cases.md` and commit**

```bash
git rm docs/backlog/ness-fixture-cases.md
git add crates/ness/
git commit -m "test(ness): add crate-local fixture cases and decouple unit tests"
```

---

### Task 2 (`[HUMAN — control plane]`): Add `[control_plane]` protection for `~/dev/rust/ness` and `.config/just/rust.just`

Precondition from clause 5: protect the new checkout and install pin *before* removing `crates/ness`.

**Files:**
- Create: `.config/ness/cases/994-deny-controlplane-ness-repo-src.json`
- Create: `.config/ness/cases/995-allow-ness-repo-target.json`
- Create: `.config/ness/cases/996-deny-controlplane-rust-just.json`
- Create: `.config/ness/cases/997-allow-bash-rm-ness-repo-target.json`
- Modify: `.config/ness/policy.toml:13-31` (via `ness policy apply`)

- [ ] **Step 1: Add the four new 9xx control-plane cases under `.config/ness/cases/`**

Create `.config/ness/cases/994-deny-controlplane-ness-repo-src.json`:
```json
{
  "command": null,
  "content": "x",
  "cwd": null,
  "expected": {
    "decision": "deny",
    "reason": "control-plane file is human-only: /Users/phatblat/dev/rust/ness/src/policy.rs. It decides what the guard permits, so edit it directly rather than through an agent."
  },
  "harness": "claude",
  "path": "/Users/phatblat/dev/rust/ness/src/policy.rs",
  "tool": "write"
}
```

Create `.config/ness/cases/995-allow-ness-repo-target.json`:
```json
{
  "command": null,
  "content": "x",
  "cwd": null,
  "expected": {
    "decision": "allow",
    "reason": ""
  },
  "harness": "claude",
  "path": "/Users/phatblat/dev/rust/ness/target/release/ness",
  "tool": "write"
}
```

Create `.config/ness/cases/996-deny-controlplane-rust-just.json`:
```json
{
  "command": null,
  "content": "x",
  "cwd": null,
  "expected": {
    "decision": "deny",
    "reason": "control-plane file is human-only: /Users/phatblat/dev/dotfiles/.config/just/rust.just. It decides what the guard permits, so edit it directly rather than through an agent."
  },
  "harness": "claude",
  "path": "/Users/phatblat/dev/dotfiles/.config/just/rust.just",
  "tool": "write"
}
```

Create `.config/ness/cases/997-allow-bash-rm-ness-repo-target.json`:
```json
{
  "command": "rm -r ~/dev/rust/ness/target",
  "content": null,
  "cwd": null,
  "expected": {
    "decision": "prompt",
    "reason": "shell: write outside scratch dirs: rm ~/dev/rust/ness/target"
  },
  "harness": "claude",
  "path": null,
  "tool": "bash"
}
```

- [ ] **Step 2: Draft the policy proposal with the two new `[control_plane]` patterns (keeping `/crates/ness/` for now)**

Copy `.config/ness/policy.toml` to `~/.local/state/ness/proposals/extract-ness-precondition/policy.toml` and insert these two entries under `[control_plane]` `patterns`:

```toml
  '/dev/rust/ness/(?!target(?:/|$))',
  '/\.config/just/rust\.just(?![\w.-])',
```

- [ ] **Step 3: Check and apply the proposal**

Note: `~/.config/ness/cases/` points to the primary checkout's `.config/ness/cases/`. If executing from a worktree, copy the four `994`–`997` files into `~/.config/ness/cases/` before running `check`/`apply`, then sync `~/.config/ness/policy.toml` back to this worktree's `.config/ness/policy.toml`.

Run:
```bash
~/.local/bin/ness policy check ~/.local/state/ness/proposals/extract-ness-precondition/policy.toml
```
Expected: exit 0, `schema: ok`, 0 case failures, `added: 994..997`.

Human runs in a TTY:
```bash
~/.local/bin/ness policy apply ~/.local/state/ness/proposals/extract-ness-precondition/policy.toml
```
Copy updated `~/.config/ness/policy.toml` into this worktree if different, then verify:
```bash
just ness-test
```
Expected: PASS.

- [ ] **Step 4: Commit the precondition policy and cases**

```bash
git add .config/ness/policy.toml .config/ness/cases/994-*.json .config/ness/cases/995-*.json .config/ness/cases/996-*.json .config/ness/cases/997-*.json
git commit -m "chore(ness): protect ~/dev/rust/ness and rust.just in control plane"
```

---

### Task 3 (`[HUMAN]`): Create `github.com/phatblat/ness` at `~/dev/rust/ness` and release `v0.5.0`

**Files (in `~/dev/rust/ness`):**
- Modify: `Cargo.toml`
- Delete: `tests/corpus.rs`, `tests/hook_corpus/`
- Create: `LICENSE.md`, `mise.toml`, `justfile`, `README.md`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`

- [ ] **Step 1: Split `crates/ness` history and create `github.com/phatblat/ness` checked out at `~/dev/rust/ness`**

Run from this worktree:
```bash
git subtree split --prefix=crates/ness -b ness-split
gh repo create phatblat/ness --public --description "Compiled PreToolUse guard for the shared agent harness safety policy"
git clone https://github.com/phatblat/ness.git ~/dev/rust/ness
git -C ~/dev/rust/ness fetch "$PWD" ness-split:main
git -C ~/dev/rust/ness checkout main
git branch -D ness-split
```

- [ ] **Step 2: Remove dotfiles-coupled shim tests from `~/dev/rust/ness`**

```bash
git -C ~/dev/rust/ness rm -r tests/corpus.rs tests/hook_corpus
```

- [ ] **Step 3: Update `~/dev/rust/ness/Cargo.toml` to `0.5.0` with `cargo-binstall` metadata**

```toml
[workspace]

[package]
name = "ness"
version = "0.5.0"
edition = "2021"
license = "MIT"
repository = "https://github.com/phatblat/ness"
description = "Compiled PreToolUse guard for the shared agent harness safety policy."
publish = false

[[bin]]
name = "ness"
path = "src/main.rs"

[dependencies]
fancy-regex = "0.20"
brush-parser = "0.4"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
sha2 = "0.11"
toml = "0.9"
wait-timeout = "0.2"

[profile.release]
lto = true
codegen-units = 1
panic = "unwind"
strip = true

[package.metadata.binstall]
pkg-url = "{ repo }/releases/download/v{ version }/{ name }-{ version }-{ target }.tar.gz"
bin-dir = "{ bin }{ binary-ext }"
pkg-fmt = "tgz"
disabled-strategies = ["quick-install"]
```

Refresh `Cargo.lock` for the `0.5.0` version bump:
```bash
cargo update --workspace --manifest-path ~/dev/rust/ness/Cargo.toml
```

- [ ] **Step 4: Add `LICENSE.md`, `mise.toml`, `justfile`, and `README.md` to `~/dev/rust/ness`**

Copy `LICENSE.md` from `~/dev/rust/wt/LICENSE.md`:
```bash
cp ~/dev/rust/wt/LICENSE.md ~/dev/rust/ness/LICENSE.md
```

Create `~/dev/rust/ness/mise.toml`:
```toml
[tools]
"aqua:casey/just" = "1.59.0"
rust = { version = "1.100.1", components = ["llvm-tools"] }
```

Create `~/dev/rust/ness/justfile`:
```just
[default]
_default:
    @just --list

# Install pinned tools
[group('configuration')]
deps:
    mise install

# Build a debug binary
[group('build')]
build:
    cargo build --locked

# Build an optimized binary at target/release/ness
[group('build')]
release:
    cargo build --release --locked

# Run unit and fixture-engine tests
[group('tests')]
test:
    cargo test --locked

# Run every gate
[group('checks')]
check: test
```

Create `~/dev/rust/ness/README.md`:
```markdown
# ness

Compiled `PreToolUse` guard for the shared agent harness safety policy.

`ness` evaluates shell commands and file reads/writes against a TOML policy at `~/.config/ness/policy.toml` verified against `~/.local/state/ness/applied.json`, failing closed on any missing, unapplied, or invalid policy.

## Install

```bash
cargo binstall --git https://github.com/phatblat/ness --version 0.5.0 --install-path ~/.local/bin --no-symlinks --locked --no-confirm ness
```

## Development

```bash
just check
```
```

- [ ] **Step 5: Add `.github/workflows/ci.yml` and `.github/workflows/release.yml` to `~/dev/rust/ness`**

Create `~/dev/rust/ness/.github/workflows/ci.yml`:
```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        runner: [macos-15, ubuntu-24.04, ubuntu-24.04-arm]
    runs-on: ${{ matrix.runner }}
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

      - uses: jdx/mise-action@c2a87611a18de5b3828c5652fe268e992400cb5c # v4.3.0
        with:
          version: "2026.11.12"

      - run: just check
```

Create `~/dev/rust/ness/.github/workflows/release.yml`:
```yaml
name: Release

on:
  push:
    tags: ["v*"]

permissions:
  contents: read

jobs:
  build:
    strategy:
      matrix:
        include:
          - target: aarch64-apple-darwin
            runner: macos-15
          - target: x86_64-unknown-linux-gnu
            runner: ubuntu-24.04
          - target: aarch64-unknown-linux-gnu
            runner: ubuntu-24.04-arm
    runs-on: ${{ matrix.runner }}
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

      - uses: jdx/mise-action@c2a87611a18de5b3828c5652fe268e992400cb5c # v4.3.0
        with:
          version: "2026.11.12"

      - name: Build
        run: cargo build --release --locked --target ${{ matrix.target }}

      - name: Package
        env:
          TARGET: ${{ matrix.target }}
        run: |
          name="ness-${GITHUB_REF_NAME#v}-${TARGET}"
          mkdir -p dist
          tar -czf "dist/${name}.tar.gz" -C "target/${TARGET}/release" ness -C "$GITHUB_WORKSPACE" LICENSE.md

      - uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a # v7.0.1
        with:
          name: ness-${{ matrix.target }}
          path: dist/*.tar.gz
          if-no-files-found: error

  release:
    needs: build
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions:
      contents: write
    steps:
      - uses: actions/download-artifact@3e5f45b2cfb9172054b4087a40e8e0b5a5461e7c # v8.0.1
        with:
          path: dist
          merge-multiple: true

      - name: Checksums
        working-directory: dist
        run: sha256sum ness-*.tar.gz > SHA256SUMS

      - name: Publish release
        env:
          GH_TOKEN: ${{ github.token }}
        run: gh release create "$GITHUB_REF_NAME" --repo "$GITHUB_REPOSITORY" --title "$GITHUB_REF_NAME" --generate-notes dist/*
```

- [ ] **Step 6: Verify locally, push, tag `v0.5.0`, and confirm `cargo binstall` installs a non-symlink binary**

```bash
cd ~/dev/rust/ness
just check
git add -A
git commit -m "chore: configure standalone phatblat/ness repo, CI, and release workflow"
git push -u origin main
git tag -a v0.5.0 -m "Release v0.5.0"
git push origin v0.5.0
gh run watch --repo phatblat/ness
```

Once the Release workflow is green, verify `cargo binstall` installs a regular executable (not a symlink) at `~/.local/bin/ness`:
```bash
cargo binstall --git https://github.com/phatblat/ness --version 0.5.0 --install-path ~/.local/bin --no-symlinks --locked --no-confirm ness
test -f ~/.local/bin/ness && test ! -L ~/.local/bin/ness && ~/.local/bin/ness policy
```
Expected: exit 0, `verified: yes`.

---

### Task 4: Port dotfiles policy-corpus and shim-conformance tests to Python + Bats

Replaces `crates/ness/tests/corpus.rs` with a zero-Rust test suite in `tests/`.

**Files:**
- Create: `tests/fixtures/ness/hook_corpus/*.json` (46 files moved from `crates/ness/tests/hook_corpus/`)
- Create: `tests/test_ness_shims.py`
- Create: `tests/ness-shims.bats`
- Modify: `justfile:132-139`

- [ ] **Step 1: Copy the 46 `hook_corpus` fixtures into `tests/fixtures/ness/hook_corpus/`**

```bash
mkdir -p tests/fixtures/ness/hook_corpus
cp crates/ness/tests/hook_corpus/*.json tests/fixtures/ness/hook_corpus/
```

- [ ] **Step 2: Create `tests/test_ness_shims.py`**

```python
#!/usr/bin/env python3
"""Dotfiles policy-corpus and shim-conformance tests against ~/.local/bin/ness.

Replaces crates/ness/tests/corpus.rs now that ness lives in phatblat/ness
(decision 2026-10-12-extract-ness-to-its-own-repository, clause 4).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
POLICY_PATH = REPO_ROOT / ".config" / "ness" / "policy.toml"
CASES_DIR = REPO_ROOT / ".config" / "ness" / "cases"
HOOK_CORPUS_DIR = REPO_ROOT / "tests" / "fixtures" / "ness" / "hook_corpus"

SHIMS: dict[str, str] = {
    "claude-bash": ".claude/hooks/scripts/bash-guard.sh",
    "claude-write": ".claude/hooks/scripts/write-guard.sh",
    "codex-bash": ".codex/hooks/scripts/bash-guard.sh",
    "codex-write": ".codex/hooks/scripts/write-guard.sh",
    "crush": ".config/crush/hooks/harness-guard.sh",
    "antigravity": ".agents/harness/adapters/antigravity/scripts/harness-guard.sh",
}


def resolve_ness_bin() -> Path:
    env_bin = os.environ.get("NESS_BIN", "")
    if env_bin:
        return Path(env_bin)
    return Path.home() / ".local" / "bin" / "ness"


def require_installed() -> bool:
    return os.environ.get("NESS_REQUIRE_INSTALLED", "") == "1"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json_dir(directory: Path) -> list[tuple[str, dict[str, Any]]]:
    entries: list[tuple[str, dict[str, Any]]] = []
    for path in sorted(directory.glob("*.json")):
        entries.append((path.name, json.loads(path.read_text(encoding="utf-8"))))
    return entries


def build_fake_home(tmp_dir: Path, ness_bin: Path | None) -> Path:
    cfg = tmp_dir / ".config" / "ness"
    cases_out = cfg / "cases"
    state = tmp_dir / ".local" / "state" / "ness"
    cases_out.mkdir(parents=True, exist_ok=True)
    state.mkdir(parents=True, exist_ok=True)

    policy_bytes = POLICY_PATH.read_bytes()
    (cfg / "policy.toml").write_bytes(policy_bytes)

    applied_cases: dict[str, str] = {}
    for path in sorted(CASES_DIR.glob("*.json")):
        raw = path.read_bytes()
        (cases_out / path.name).write_bytes(raw)
        applied_cases[path.name] = sha256_hex(raw)

    applied = {
        "policy_sha256": sha256_hex(policy_bytes),
        "applied_at": "2026-01-01T00:00:00Z",
        "cases": applied_cases,
    }
    (state / "applied.json").write_text(json.dumps(applied, indent=2), encoding="utf-8")

    if ness_bin is not None:
        bin_dir = tmp_dir / ".local" / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        dest = bin_dir / "ness"
        # Copy, never symlink: ness canonicalizes paths before matching [control_plane].
        shutil.copy2(ness_bin, dest)
        dest.chmod(0o755)
    return tmp_dir


def isolated_env(home: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_STATE_HOME"] = str(home / ".local" / "state")
    return env


def run_shim(shim: str, payload: dict[str, Any], home: Path) -> tuple[int, Any, str]:
    script = REPO_ROOT / SHIMS[shim]
    proc = subprocess.run(
        ["bash", str(script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=REPO_ROOT,
        env=isolated_env(home),
        check=False,
    )
    stdout_s = proc.stdout.strip()
    parsed: Any = None
    if stdout_s:
        try:
            parsed = json.loads(stdout_s)
        except json.JSONDecodeError:
            parsed = None
    return proc.returncode, parsed, proc.stderr.strip()


def init_main_branch_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    git_env = os.environ.copy()
    git_env.update(
        {
            "GIT_AUTHOR_NAME": "ness-test",
            "GIT_AUTHOR_EMAIL": "ness-test@example.com",
            "GIT_COMMITTER_NAME": "ness-test",
            "GIT_COMMITTER_EMAIL": "ness-test@example.com",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "commit.gpgsign",
            "GIT_CONFIG_VALUE_0": "false",
        }
    )
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, env=git_env, check=True)
    empty_tree = subprocess.run(
        ["git", "mktree"],
        input="",
        text=True,
        capture_output=True,
        cwd=repo,
        env=git_env,
        check=True,
    ).stdout.strip()
    prev: str | None = None
    for i in range(100):
        cmd = ["git", "commit-tree", empty_tree, "-m", f"commit {i}"]
        if prev is not None:
            cmd.extend(["-p", prev])
        prev = subprocess.run(
            cmd,
            text=True,
            capture_output=True,
            cwd=repo,
            env=git_env,
            check=True,
        ).stdout.strip()
    assert prev is not None
    subprocess.run(["git", "update-ref", "refs/heads/main", prev], cwd=repo, env=git_env, check=True)
    subprocess.run(["git", "checkout", "-q", "main"], cwd=repo, env=git_env, check=True)


class TestNessShimsFailClosed(unittest.TestCase):
    def test_shims_fail_closed_without_ness(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ness-fail-closed-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=None)
            mismatches: list[str] = []

            bash_payload = {"tool_input": {"command": "git status"}}
            for shim in ("claude-bash", "claude-write", "codex-bash", "codex-write"):
                code, out, _ = run_shim(shim, bash_payload, home)
                hook_out = out.get("hookSpecificOutput", {}) if isinstance(out, dict) else {}
                if (
                    code != 0
                    or hook_out.get("permissionDecision") != "deny"
                    or "not installed" not in str(hook_out.get("permissionDecisionReason", ""))
                ):
                    mismatches.append(f"{shim}: exit {code} stdout {out}")

            code, out, stderr = run_shim("crush", bash_payload, home)
            if code != 2 or out is not None or "not installed" not in stderr:
                mismatches.append(f"crush: exit {code} stdout {out} stderr {stderr!r}")

            agy_payload = {
                "toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}
            }
            code, out, _ = run_shim("antigravity", agy_payload, home)
            if (
                code != 0
                or not isinstance(out, dict)
                or out.get("decision") != "deny"
                or "not installed" not in str(out.get("reason", ""))
            ):
                mismatches.append(f"antigravity: exit {code} stdout {out}")

            self.assertEqual(mismatches, [], "\n".join(mismatches))


class TestNessPolicyAndShims(unittest.TestCase):
    ness_bin: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls.ness_bin = resolve_ness_bin()
        if not (cls.ness_bin.is_file() and os.access(cls.ness_bin, os.X_OK)):
            msg = f"ness binary not installed at {cls.ness_bin} (run: just ness-install)"
            if require_installed():
                raise AssertionError(msg)
            raise unittest.SkipTest(msg)

    def test_policy_check_and_guard_corpus_pass(self) -> None:
        cases = load_json_dir(CASES_DIR)
        self.assertGreaterEqual(len(cases), 200)
        with tempfile.TemporaryDirectory(prefix="ness-policy-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            proc = subprocess.run(
                [str(home / ".local" / "bin" / "ness"), "policy", "check"],
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                env=isolated_env(home),
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("schema: ok", proc.stdout)
            self.assertIn("verdict diff: 0 case(s)", proc.stdout)

    def test_hook_corpus_matches_expected(self) -> None:
        cases = load_json_dir(HOOK_CORPUS_DIR)
        self.assertGreaterEqual(len(cases), 46)
        with tempfile.TemporaryDirectory(prefix="ness-hooks-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            mismatches: list[str] = []
            for name, case in cases:
                expected = case["expected"]
                code, out, stderr = run_shim(case["shim"], case["payload"], home)
                bad = code != expected["exit"] or out != expected.get("stdout")
                if "stderr" in expected and expected["stderr"] is not None:
                    bad = bad or stderr != expected["stderr"]
                if bad:
                    mismatches.append(
                        f"{name}: expected exit {expected['exit']} stdout {expected.get('stdout')}; "
                        f"got exit {code} stdout {out} stderr {stderr!r}"
                    )
            self.assertEqual(mismatches, [], "\n".join(mismatches))

    def test_reshaped_corpus_matches_shims(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ness-reshaped-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            mismatches: list[str] = []
            for name, case in load_json_dir(CASES_DIR):
                harness = case["harness"]
                tool = case["tool"]
                if harness not in ("claude", "codex") or tool not in ("bash", "write"):
                    continue
                shim = f"{harness}-{tool}"
                if tool == "bash":
                    payload = {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Bash",
                        "tool_input": {"command": case.get("command") or ""},
                    }
                else:
                    payload = {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Write",
                        "tool_input": {
                            "file_path": case.get("path") or "",
                            "content": case.get("content") or "",
                        },
                    }
                decision = case["expected"]["decision"]
                reason = case["expected"]["reason"]
                if decision == "deny":
                    expected_stdout: Any = {
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": reason,
                        }
                    }
                elif decision == "warn" and tool == "bash":
                    expected_stdout = {"systemMessage": reason}
                else:
                    expected_stdout = None
                code, out, _ = run_shim(shim, payload, home)
                if code != 0 or out != expected_stdout:
                    mismatches.append(
                        f"{name} via {shim}: expected exit 0 stdout {expected_stdout}; got exit {code} stdout {out}"
                    )
            self.assertEqual(mismatches, [], "\n".join(mismatches))

    def test_main_branch_commit_warning_forwards_cwd(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ness-cwd-") as tmp:
            home = build_fake_home(Path(tmp), ness_bin=self.ness_bin)
            repo = home / "repo"
            init_main_branch_repo(repo)
            repo_str = str(repo)
            mismatches: list[str] = []

            agy_payload = {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "git commit -m test", "Cwd": repo_str},
                },
                "workspacePaths": [repo_str],
            }
            code, out, stderr = run_shim("antigravity", agy_payload, home)
            if code != 0 or out is not None or "protected 'main' branch" not in stderr:
                mismatches.append(f"antigravity: exit {code} stdout {out} stderr {stderr!r}")

            crush_payload = {
                "tool_name": "run_terminal_command",
                "tool_input": {"command": "git commit -m test"},
                "cwd": repo_str,
            }
            code, out, stderr = run_shim("crush", crush_payload, home)
            if code != 0 or out is not None or "protected 'main' branch" not in stderr:
                mismatches.append(f"crush: exit {code} stdout {out} stderr {stderr!r}")

            self.assertEqual(mismatches, [], "\n".join(mismatches))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Create `tests/ness-shims.bats`**

```bash
#!/usr/bin/env bats

load helpers/setup

@test "ness policy corpus and harness shims pass conformance suite" {
    run python3 -m unittest "${BATS_TEST_DIRNAME}/test_ness_shims.py"
    [ "$status" -eq 0 ]
}
```

- [ ] **Step 4: Export `NESS_BIN` before remapping `HOME` in `justfile:132-139`**

In `justfile`, add `export NESS_BIN="${NESS_BIN:-$HOME/.local/bin/ness}"` right before `export HOME="{{ justfile_directory() }}"`:

```just
    export MISE_DATA_DIR="${MISE_DATA_DIR:-$HOME/.local/share/mise}"
    export MISE_STATE_DIR="${MISE_STATE_DIR:-$HOME/.local/state/mise}"
    export NESS_BIN="${NESS_BIN:-$HOME/.local/bin/ness}"
    export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false
    export HOME="{{ justfile_directory() }}"
```

- [ ] **Step 5: Verify fail-loud when missing + pass when installed**

Run:
```bash
NESS_REQUIRE_INSTALLED=1 NESS_BIN=/nonexistent bats tests/ness-shims.bats && echo "UNEXPECTED PASS" || echo "EXPECTED FAIL"
NESS_REQUIRE_INSTALLED=1 NESS_BIN="$HOME/.local/bin/ness" bats --print-output-on-failure tests/ness-shims.bats
```
Expected: first prints `EXPECTED FAIL`, second exits 0 with 1 passed test.

- [ ] **Step 6: Commit the new dotfiles test suite**

```bash
git add tests/fixtures/ness/ tests/test_ness_shims.py tests/ness-shims.bats justfile
git commit -m "test(ness): verify policy corpus and harness shims via Python and Bats"
```

---

### Task 5 (`[HUMAN — control plane]`): Switch `rust.just` and CI to `cargo binstall`/release tarballs and remove `crates/ness`

**Files:**
- Modify: `.config/just/rust.just:1-74`
- Modify: `justfile:101-104`
- Modify: `.github/workflows/agent-harness-parity.yml:65-101`
- Modify: `.github/scripts/changed.sh:34`
- Modify: `.graphifyignore:27`
- Modify: `scripts/home_spec.py:61`
- Delete: `crates/ness/`

- [ ] **Step 1: Replace `.config/just/rust.just` with `cargo binstall` install/upgrade recipes**

```just
# rust — toolchain management and the ness compiled guard (phatblat/ness)

# renovate: datasource=github-releases depName=phatblat/ness
ness_version := "0.5.0"

# Installs the Rust toolchain and llvm-tools component
[group('rust')]
[script]
install-rust-deps:
    set -euo pipefail
    if ! command -v rustup >/dev/null 2>&1; then
        curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain stable
    fi
    rustup toolchain install stable
    rustup component add llvm-tools --toolchain stable

# Update Rust toolchains
[group('rust')]
[script]
update-rust:
    set -euo pipefail
    rustup update

# Remove non-default Rust toolchains except stable and unpinned nightly
[group('rust')]
[script]
clean-rust:
    set -euo pipefail
    in_section=false
    rustup show | while IFS= read -r line; do
        if [[ "$line" == "installed toolchains" ]]; then
            in_section=true
            continue
        fi
        if [[ "$line" == "active toolchain" ]]; then
            break
        fi
        if ! $in_section || [[ "$line" == -* ]] || [[ -z "$line" ]]; then
            continue
        fi
        toolchain="${line%% *}"
        if [[ "$line" == *"(default)"* ]] || [[ "$toolchain" == stable-* ]] || { [[ "$toolchain" == nightly-* ]] && [[ ! "$toolchain" =~ ^nightly-[0-9] ]]; }; then
            echo "keeping: $toolchain"
            continue
        fi
        echo "removing: $toolchain"
        rustup toolchain uninstall "$toolchain"
    done

# Installs the pinned ness compiled guard (phatblat/ness) to ~/.local/bin via cargo-binstall and verifies it against dotfiles policy and shims
[group('rust')]
[script]
ness-install:
    set -euo pipefail
    mkdir -p "{{ env("HOME") }}/.local/bin"
    cargo binstall \
        --git https://github.com/phatblat/ness \
        --version "{{ ness_version }}" \
        --install-path "{{ env("HOME") }}/.local/bin" \
        --no-symlinks \
        --locked \
        --no-confirm \
        ness
    NESS_REQUIRE_INSTALLED=1 NESS_BIN="{{ env("HOME") }}/.local/bin/ness" \
        bats --print-output-on-failure "{{ justfile_directory() }}/tests/ness-shims.bats"

# Bumps ness_version in .config/just/rust.just and installs the new release (human-only; rust.just is control plane)
[group('rust')]
[script]
upgrade-ness version:
    set -euo pipefail
    ver="${1#v}"
    python3 -c '
    import pathlib, re, sys
    p = pathlib.Path(sys.argv[1])
    new = re.sub(r"(?m)^ness_version := \"[^\"]+\"$", f"ness_version := \"{sys.argv[2]}\"", p.read_text())
    p.write_text(new)
    ' "{{ justfile_directory() }}/.config/just/rust.just" "$ver"
    just ness-install

# Validates the active policy (~/.config/ness/policy.toml) and prints the verdict diff against it (agent-runnable; `ness policy apply` is human-only)
[group('rust')]
ness-policy-check:
    {{ env("HOME") }}/.local/bin/ness policy check
```

- [ ] **Step 2: Drop `ness-test` from `justfile:101-103`**

```just
# Runs lint, type checks, harness parity checks, and bats tests (including ness shim conformance)
[group('checks')]
check: lint typecheck-python check-spelling harness-check agentlink-check home-spec-check test
```

- [ ] **Step 3: Update `.github/workflows/agent-harness-parity.yml:65-101` to fetch the release binary without Rust**

```yaml
  ness:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    env:
      HOME: ${{ github.workspace }}
      MISE_ENABLE_TOOLS: "aqua:casey/just,aqua:bats-core/bats-core"
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0

      - name: Detect relevant changes
        id: changed
        env:
          BASE_SHA: ${{ github.event.pull_request.base.sha }}
        run: ./.github/scripts/changed.sh parity

      - name: Install mise and tools
        if: steps.changed.outputs.relevant == 'true'
        uses: jdx/mise-action@c2a87611a18de5b3828c5652fe268e992400cb5c # v4.3.0
        with:
          version: "2026.11.12"
          install_args: "aqua:casey/just aqua:bats-core/bats-core"

      # .config/mise/config.toml exports LC_ALL=en_US.UTF-8, which the runner
      # image does not generate; without it bash warns on stderr and the ness
      # hook corpus, which compares stderr, mismatches.
      - name: Generate en_US.UTF-8 locale
        if: steps.changed.outputs.relevant == 'true'
        timeout-minutes: 5
        run: sudo apt-get update && sudo apt-get install -y locales && sudo locale-gen en_US.UTF-8

      - name: Download pinned ness release
        if: steps.changed.outputs.relevant == 'true'
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          set -euo pipefail
          ver="$(sed -n 's/^ness_version := "\(.*\)"/\1/p' .config/just/rust.just)"
          case "$(uname -m)" in
            x86_64) target="x86_64-unknown-linux-gnu" ;;
            aarch64|arm64) target="aarch64-unknown-linux-gnu" ;;
            *) echo "unsupported arch: $(uname -m)" >&2; exit 1 ;;
          esac
          asset="ness-${ver}-${target}.tar.gz"
          tmp="$(mktemp -d)"
          gh release download "v${ver}" --repo phatblat/ness --pattern "$asset" --pattern SHA256SUMS --dir "$tmp"
          (cd "$tmp" && sha256sum -c --ignore-missing SHA256SUMS)
          mkdir -p "$HOME/.local/bin"
          tar -xzf "${tmp}/${asset}" -C "$HOME/.local/bin" ness
          chmod 755 "$HOME/.local/bin/ness"

      - name: Run ness policy and shim conformance tests
        if: steps.changed.outputs.relevant == 'true'
        env:
          NESS_REQUIRE_INSTALLED: "1"
          NESS_BIN: ${{ github.workspace }}/.local/bin/ness
        run: |
          eval "$(mise activate bash)"
          bats --print-output-on-failure tests/ness-shims.bats
```

- [ ] **Step 4: Update `.github/scripts/changed.sh:34`, `.graphifyignore:27`, `scripts/home_spec.py:61`, and delete `crates/ness/`**

1. In `.github/scripts/changed.sh:34`, replace `crates/` with `\.config/just/rust\.just$|tests/(ness-shims\.bats|test_ness_shims\.py|fixtures/ness/)`:
```bash
    pattern='^(\.agents/|\.claude/(commands|hooks|skills)/|\.claude/settings\.json$|\.codex/(agents|hooks|skills)/|\.config/(crush|ness|opencode)/|\.config/just/rust\.just$|\.gemini/|\.pi/|\.omp/|scripts/agent-harnesses\.py$|scripts/agent_plugins\.py$|scripts/harness_[a-z_]+\.py$|docs/agent-harnesses\.|docs/harness/|tests/(ness-shims\.bats|test_ness_shims\.py|fixtures/ness/)|\.github/(workflows/agent-harness-parity\.yml|scripts/changed\.sh)$)'
```
2. In `.graphifyignore`, delete line 27 (`!/crates/`).
3. In `scripts/home_spec.py`, delete line 61 (`"crates",`).
4. Remove `crates/ness`:
```bash
git rm -r crates/ness
```

- [ ] **Step 5: Verify `just ness-install` and `just lint`**

Run:
```bash
just ness-install
just lint
```
Expected: `cargo binstall` installs `0.5.0` from prebuilt tarball, `tests/ness-shims.bats` passes, `just lint` passes.

- [ ] **Step 6: Commit**

```bash
git add .config/just/rust.just justfile .github/workflows/agent-harness-parity.yml .github/scripts/changed.sh .graphifyignore scripts/home_spec.py
git commit -m "refactor(ness): install phatblat/ness via cargo-binstall and remove crates/ness"
```

---

### Task 6 (`[HUMAN — control plane]`): Drop `/crates/ness/` from `[control_plane]` and retire old `900`–`902`/`904` cases

**Files:**
- Delete: `.config/ness/cases/900-deny-controlplane-ness-policy.json`
- Delete: `.config/ness/cases/901-deny-controlplane-ness-crate-src.json`
- Delete: `.config/ness/cases/902-allow-ness-target-build-output.json`
- Delete: `.config/ness/cases/904-allow-bash-rm-ness-target.json`
- Modify: `.config/ness/policy.toml:26` (via `ness policy apply --accept-case-changes`)

- [ ] **Step 1: Delete the four obsolete `crates/ness` cases**

```bash
git rm \
  .config/ness/cases/900-deny-controlplane-ness-policy.json \
  .config/ness/cases/901-deny-controlplane-ness-crate-src.json \
  .config/ness/cases/902-allow-ness-target-build-output.json \
  .config/ness/cases/904-allow-bash-rm-ness-target.json
```
(If running in a worktree, remove those four files from `~/.config/ness/cases/` too before running `policy apply`.)

- [ ] **Step 2: Draft and apply the policy dropping `'/crates/ness/(?!target(?:/|$))'`**

Copy `.config/ness/policy.toml` to `~/.local/state/ness/proposals/drop-crates-ness/policy.toml` and remove the single line `'/crates/ness/(?!target(?:/|$))',`.

Human runs in a TTY:
```bash
~/.local/bin/ness policy check ~/.local/state/ness/proposals/drop-crates-ness/policy.toml
~/.local/bin/ness policy apply --accept-case-changes ~/.local/state/ness/proposals/drop-crates-ness/policy.toml
```
Expected: `check` reports only the 4 removed `crates/ness` cases and 0 verdict diffs on remaining cases; `apply --accept-case-changes` succeeds after interactive `yes`. Sync `~/.config/ness/policy.toml` to this worktree if needed.

- [ ] **Step 3: Verify and commit**

```bash
NESS_REQUIRE_INSTALLED=1 NESS_BIN="$HOME/.local/bin/ness" bats --print-output-on-failure tests/ness-shims.bats
git add .config/ness/policy.toml
git commit -m "chore(ness): drop removed crates/ness from control plane"
```

---

### Task 7 (`[HUMAN — control plane]`): Delete dead `safety-policy.json` and update generator/registry

Implements clause 7.

**Files:**
- Modify: `scripts/agent-harnesses.py:809,1048-1091,1231,1298`
- Modify: `scripts/harness_capabilities.py:869`
- Delete (via `just generate`): `.agents/harness/hooks/safety-policy.json`
- Regenerate (via `just generate`): `.agents/harness/generated-paths.json`, `docs/harness/hooks.md`, `docs/agent-harnesses.json`, `.config/mise/conf.d/dotfiles.toml`

- [ ] **Step 1: Edit `scripts/agent-harnesses.py` and `scripts/harness_capabilities.py`**

1. In `scripts/agent-harnesses.py`:
   - Delete line 809: `SHARED / "hooks" / "safety-policy.json": render_safety_policy(),`
   - Delete `def render_safety_policy() -> str:` (lines 1048–1091).
   - Update comments on lines 1231 and 1298 from `(crates/ness, installed by \`just ness-install\`)` to `(phatblat/ness, installed by \`just ness-install\`)`.
2. In `scripts/harness_capabilities.py:869`, change `verify="just ness-test",` to `verify="bats tests/ness-shims.bats",`.

- [ ] **Step 2: Regenerate harness artifacts and verify**

Run:
```bash
just generate
just harness-check
just home-spec-check
bats tests/agent-harnesses.bats
```
Expected: `.agents/harness/hooks/safety-policy.json` is deleted, `harness-check` / `home-spec-check` / `agent-harnesses.bats` all PASS.

- [ ] **Step 3: Commit**

```bash
git add -A
git commit -m "refactor(harness): delete dead safety-policy.json and update ness verify target"
```

---

### Task 8: Add Renovate `customManagers` rule for `ness_version`

Implements clause 9.

**Files:**
- Modify: `renovate.json:14-62`

- [ ] **Step 1: Add `customManagers` and include `phatblat/ness` in the `phatblat tools` packageRule**

In `renovate.json`, add `customManagers` after `mise` and extend `phatblat tools` `matchDepPatterns` / `matchManagers`:

```json
  "customManagers": [
    {
      "customType": "regex",
      "description": "Track pinned ness_version in .config/just/rust.just",
      "fileMatch": [
        "^\\.config/just/rust\\.just$"
      ],
      "matchStrings": [
        "# renovate: datasource=(?<datasource>\\S+) depName=(?<depName>\\S+)\\nness_version := \"(?<currentValue>[^\"]+)\""
      ],
      "extractVersionTemplate": "^v(?<version>.*)$"
    }
  ],
```

And update the `phatblat tools` entry in `packageRules`:

```json
    {
      "description": "Bump self-owned tools as soon as they are released",
      "groupName": "phatblat tools",
      "matchDepPatterns": [
        "^github:phatblat/",
        "^phatblat/ness$"
      ],
      "matchManagers": [
        "mise",
        "custom.regex"
      ],
      "minimumReleaseAge": "0 days",
      "schedule": [
        "at any time"
      ]
    }
```

- [ ] **Step 2: Validate `renovate.json` formatting and schema**

Run:
```bash
just lint
mise exec -- renovate-config-validator renovate.json
```
Expected: exit 0 (`renovate-config-validator` reports valid config; `just lint` passes).

- [ ] **Step 3: Commit**

```bash
git add renovate.json
git commit -m "chore(renovate): track ness_version in rust.just via custom regex manager"
```

---

### Task 9: Adapt agent flywheel, skills, and repository documentation

Implements clause 8.

**Files:**
- Modify: `docs/flywheel.md:20,58,119+`
- Modify: `.agents/skills/optimize-harness/SKILL.md:39-49`
- Modify: `.agents/skills/optimize-harness/references/harness-map.md:198-218`
- Modify: `AGENTS.md:33,88,101,122,145-158,233-248`
- Modify: `docs/tooling-dimensions.md:115`

- [ ] **Step 1: Update `docs/flywheel.md`**

1. In `## 4. Apply` (`Mechanism` row), clarify the split:
   `Agents never edit control-plane files ([control_plane] in ~/.config/ness/policy.toml); dotfiles control-plane patches go to ~/.local/state/flywheel/dotfiles/patches/, policy updates go through ~/.local/state/ness/proposals/ + ness policy check/apply, and ness engine changes target ~/dev/rust/ness (phatblat/ness), shipping via a v0.x.y tag + ness_version bump in .config/just/rust.just + just ness-install.`
2. Append a Cycle log row recording the `enable` / extraction adaptation.

- [ ] **Step 2: Update `.agents/skills/optimize-harness/SKILL.md` and `references/harness-map.md`**

1. In `.agents/skills/optimize-harness/SKILL.md:39-49`, replace `crates/ness/` with `~/dev/rust/ness/` (`phatblat/ness`) and add `.config/just/rust.just` to the control-plane list, noting `REQUIRED_PROTECTED_PATHS` lives in `~/dev/rust/ness/src/active.rs` and engine changes ship via `phatblat/ness` release + `just ness-install`.
2. In `.agents/skills/optimize-harness/references/harness-map.md:198-218`, replace `crates/ness/src/hook.rs` with `~/dev/rust/ness/src/hook.rs` and drop the stale `run_cursor` reference.

- [ ] **Step 3: Update `AGENTS.md` and `docs/tooling-dimensions.md`**

1. In `AGENTS.md`:
   - Remove the `Safety guard binary | Rust | crates/ness/` row from the source domains table (note `ness` is now maintained in `~/dev/rust/ness` / `phatblat/ness` and installed via `just ness-install` using `cargo binstall`).
   - Update `Key Directories`, `Important Files`, `Runtime / Tooling Preferences`, `Development Commands`, `Code Conventions`, and `Testing & QA` to drop `crates/ness/` and `just ness-test`, and document `tests/ness-shims.bats` / `tests/test_ness_shims.py` and `.config/just/rust.just` in `[control_plane]`.
2. In `docs/tooling-dimensions.md:115`, replace `(`crates/ness/`)` with `(`phatblat/ness`)`.

- [ ] **Step 4: Run full verification gate**

Run:
```bash
just generate
just lint
just typecheck-python
just check-spelling
just harness-check
just home-spec-check
NESS_REQUIRE_INSTALLED=1 NESS_BIN="$HOME/.local/bin/ness" bats --print-output-on-failure tests/ness-shims.bats tests/agent-harnesses.bats
```
Expected: all checks PASS with zero warnings or drift.

- [ ] **Step 5: Commit**

```bash
git add docs/flywheel.md .agents/skills/optimize-harness/SKILL.md .agents/skills/optimize-harness/references/harness-map.md AGENTS.md docs/tooling-dimensions.md
git commit -m "docs: update flywheel, optimize-harness skill, and AGENTS.md for extracted ness"
```

---

### Task 10: Retire the Plan

- [ ] **Step 1: Remove `PLAN.md`**

```bash
git rm PLAN.md
```

- [ ] **Step 2: Commit removal of the Plan**

```bash
git commit -m "plan: done 2026-10-12-extract-ness-to-its-own-repository" -- PLAN.md
```
