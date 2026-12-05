//! Shared decision path for both subcommands: safety policy plus the
//! generated-artifact override, matching `command_guard`'s wrapping of
//! `evaluate()` (`scripts/agent-harnesses.py:695-725`).

use crate::manifest::generated_path_warning;
use crate::policy::{self, GuardDecision};
use crate::policy_file::Compiled;
use std::path::Path;

pub fn evaluate_with_manifest(
    p: Result<&Compiled, &str>,
    tool: &str,
    command: &str,
    path: &str,
    content: &str,
    cwd: &str,
    manifest_path: &Path,
) -> GuardDecision {
    let p = match p {
        Ok(p) => p,
        Err(reason) => return GuardDecision::deny(reason),
    };
    let decision = policy::evaluate(p, tool, command, path, content, cwd);
    if decision.allowed() && !path.is_empty() {
        let warning = generated_path_warning(tool, path, cwd, manifest_path);
        if !warning.is_empty() {
            return GuardDecision::deny(warning);
        }
    }
    decision
}

/// The JSON verdict shape shared by `ness guard` and the normalized hook
/// modes (crush, antigravity): `{harness, tool, decision,
/// reason}`.
pub fn verdict_json(harness: &str, tool: &str, decision: &GuardDecision) -> serde_json::Value {
    serde_json::json!({
        "harness": harness,
        "tool": tool,
        "decision": decision.decision,
        "reason": decision.reason,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn load_error_denies_bash_with_the_reason() {
        let d = evaluate_with_manifest(
            Err("policy not applied"),
            "bash",
            "ls",
            "",
            "",
            "",
            Path::new("/nonexistent"),
        );
        assert_eq!(d.decision, "deny");
        assert_eq!(d.reason, "policy not applied");
    }

    #[test]
    fn load_error_denies_harmless_write_with_the_reason() {
        let d = evaluate_with_manifest(
            Err("policy not applied"),
            "write",
            "",
            "/tmp/ness-guard-eval-harmless.txt",
            "x",
            "",
            Path::new("/nonexistent"),
        );
        assert_eq!(d.decision, "deny");
        assert_eq!(d.reason, "policy not applied");
    }

    #[test]
    fn relative_write_and_read_resolve_against_cwd() {
        let policy_text = std::fs::read_to_string(
            Path::new(env!("CARGO_MANIFEST_DIR")).join("../../.config/ness/policy.toml"),
        )
        .expect("read policy.toml");
        let compiled = crate::policy_file::parse(&policy_text)
            .expect("parse policy")
            .compile()
            .expect("compile policy");

        let d_cp = evaluate_with_manifest(
            Ok(&compiled),
            "write",
            "",
            "agent-harnesses.py",
            "x",
            "/Users/phatblat/dev/dotfiles/scripts",
            Path::new("/nonexistent"),
        );
        assert_eq!(d_cp.decision, "deny");

        let d_read = evaluate_with_manifest(
            Ok(&compiled),
            "read",
            "",
            "auth.json",
            "",
            "/Users/phatblat/.pi/agent",
            Path::new("/nonexistent"),
        );
        assert_eq!(d_read.decision, "deny");

        let d_read_ok = evaluate_with_manifest(
            Ok(&compiled),
            "read",
            "",
            "README.md",
            "",
            "/Users/phatblat/dev/dotfiles",
            Path::new("/nonexistent"),
        );
        assert_eq!(d_read_ok.decision, "allow");
    }
}
