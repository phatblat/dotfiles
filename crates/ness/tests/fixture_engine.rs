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
        .current_dir(home)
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
        .current_dir(&*home)
        .env("HOME", &*home)
        .output()
        .unwrap();
    let stdout = String::from_utf8_lossy(&out.stdout);
    assert_eq!(out.status.code(), Some(0), "{stdout}");
    assert!(stdout.contains("schema: ok"), "{stdout}");
    assert!(stdout.contains("0 failed"), "{stdout}");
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
        .current_dir(&*home)
        .env("HOME", &*home)
        .output()
        .unwrap();
    let stdout = String::from_utf8_lossy(&out.stdout);
    assert_eq!(out.status.code(), Some(1), "{stdout}");
    assert!(
        stdout.contains("010-deny-credential-disclosure.json"),
        "{stdout}"
    );
    assert!(stdout.contains("verdict diff: 1 case(s)"), "{stdout}");
    assert!(
        stdout.contains("removed: 001-allow-bash-git-status.json"),
        "{stdout}"
    );
}

#[test]
fn policy_apply_refuses_without_tty_and_rejects_for_tests_flag() {
    let home = fixture_home();
    let out = Command::new(built_ness())
        .args(["policy", "apply"])
        .current_dir(&*home)
        .env("HOME", &*home)
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("requires a terminal"));

    let out = Command::new(built_ness())
        .args(["policy", "apply", "--for-tests"])
        .current_dir(&*home)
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
        .current_dir(&*home)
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
        out.pointer("/hookSpecificOutput/permissionDecision")
            .and_then(Value::as_str),
        Some("deny")
    );
    assert_eq!(
        out.pointer("/hookSpecificOutput/permissionDecisionReason")
            .and_then(Value::as_str),
        Some("Privilege escalation blocked")
    );

    // Codex interactive shell deny
    let (code, out, _) = run_hook(
        &home,
        &["--harness", "codex", "--tool", "bash"],
        &serde_json::json!({"tool_input": {"command": "bash"}}),
    );
    assert_eq!(code, 0);
    assert_eq!(
        out.pointer("/hookSpecificOutput/permissionDecision")
            .and_then(Value::as_str),
        Some("deny")
    );
    assert_eq!(
        out.pointer("/hookSpecificOutput/permissionDecisionReason")
            .and_then(Value::as_str),
        Some("Interactive shell/REPL launch blocked: input sent with write_stdin never re-runs the guard. Run each command directly.")
    );

    // Crush bash deny (exits 2, reason on stderr)
    let (code, out, stderr) = run_hook(
        &home,
        &["--harness", "crush"],
        &serde_json::json!({"tool_name": "bash", "tool_input": {"command": "sudo ls"}}),
    );
    assert_eq!(code, 2);
    assert_eq!(out, Value::Null);
    assert!(stderr.contains("Privilege escalation blocked"), "{stderr}");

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
    assert_eq!(
        out.get("reason").and_then(Value::as_str),
        Some("Privilege escalation blocked")
    );
}
