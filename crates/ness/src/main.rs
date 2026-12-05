mod active;
mod guard_eval;
mod hook;
mod manifest;
mod paths;
mod policy;
mod policy_cmd;
mod shell;
mod policy_file;
use policy_file::Compiled;
use std::collections::HashMap;
use std::path::{Path, PathBuf};
const USAGE: &str = "\
usage: ness <guard|hook|policy> ... | ness [--version | --help]
subcommands:
  guard    run the guard (see `ness guard --help`)
  hook     run the hook adapter (see `ness hook --help`)
  policy   policy actions: check, apply, active

flags:
  -V, --version   print version and exit
  -h, --help      print this text and exit
";

/// Hand-rolled `--flag value` parser (no CLI dependency is in scope for this
/// crate; see the de-risk plan's fixed dependency list). Mirrors
/// `parse_guard_args`' flag_map (`scripts/agent-harnesses.py:2170-2206`) in
/// spirit: every flag takes exactly one value, unknown flags are rejected.
fn parse_flags(args: &[String]) -> Result<HashMap<String, String>, String> {
    let mut out = HashMap::new();
    let mut i = 0;
    while i < args.len() {
        let key = &args[i];
        let Some(name) = key.strip_prefix("--") else {
            return Err(format!("unexpected argument: {key}"));
        };
        let Some(value) = args.get(i + 1) else {
            return Err(format!("flag {key} requires a value"));
        };
        out.insert(name.to_string(), value.clone());
        i += 2;
    }
    Ok(out)
}

fn manifest_path(root: &Path) -> PathBuf {
    root.join(".agents")
        .join("harness")
        .join("generated-paths.json")
}

/// Default `--cwd` when the flag is omitted, matching `parse_guard_args`'
/// `"cwd": str(ROOT)` default (`scripts/agent-harnesses.py:2196`). See
/// `paths::find_root` for how ROOT is derived for a compiled, installed
/// binary versus Python's script-location comparison.
fn default_cwd() -> String {
    paths::find_root().to_string_lossy().into_owned()
}

/// `ness guard --harness <slug> --tool <name> [--command|--path|--content|--cwd]
/// [--approved <newline-separated prompt reasons>]`
/// — drop-in for `python3 scripts/agent-harnesses.py guard …`
/// (`command_guard`, agent-harnesses.py:695-725). `--approved` carries
/// command-level reasons the omp hook's user approved for the session.
fn run_guard(p: Result<&Compiled, &str>, flags: &HashMap<String, String>) -> i32 {
    let Some(harness) = flags.get("harness") else {
        eprintln!("ness guard: --harness is required");
        return 2;
    };
    let Some(tool) = flags.get("tool") else {
        eprintln!("ness guard: --tool is required");
        return 2;
    };
    let command = flags.get("command").cloned().unwrap_or_default();
    let raw_path = flags.get("path").cloned().unwrap_or_default();
    let path = if harness == "pi" {
        raw_path.strip_prefix('@').unwrap_or(&raw_path).to_string()
    } else {
        raw_path
    };
    let content = flags.get("content").cloned().unwrap_or_default();
    let cwd = flags.get("cwd").cloned().unwrap_or_else(default_cwd);

    let root = paths::find_root();
    let manifest = manifest_path(&root);
    let decision =
        guard_eval::evaluate_with_manifest(p, tool, &command, &path, &content, &cwd, &manifest);

    let payload = guard_eval::verdict_json(harness, tool, &decision);
    println!("{payload}");
    if decision.allowed() {
        0
    } else {
        2
    }
}

/// `ness hook --harness <slug> [--tool <write|bash>]` — see `hook.rs`.
/// `--tool` is required for `claude`/`codex` (which subcommand of the
/// two-shim chain they replace is not derivable from the payload alone) and
/// rejected for `crush`/`antigravity` (each of those sends
/// a single normalized payload that classifies itself).
fn run_hook(p: Result<&Compiled, &str>, flags: &HashMap<String, String>) -> i32 {
    let Some(harness) = flags.get("harness") else {
        eprintln!("ness hook: --harness is required");
        return 2;
    };
    let cwd = flags.get("cwd").cloned().unwrap_or_else(default_cwd);
    let root = paths::find_root();
    let manifest = manifest_path(&root);

    match harness.as_str() {
        "claude" | "codex" => {
            let Some(tool) = flags.get("tool") else {
                eprintln!("ness hook: --tool is required (write or bash)");
                return 2;
            };
            match tool.as_str() {
                "bash" => hook::run_bash(p, harness, &cwd, &manifest),
                "write" => hook::run_write(p, harness, &cwd, &manifest),
                other => {
                    eprintln!("ness hook: unsupported --tool '{other}' (expected write or bash)");
                    return 2;
                }
            }
            // Hook responses always exit 0: Claude/Codex read the decision
            // from the presence (or absence) of `hookSpecificOutput` in
            // stdout JSON, not from the process exit code — unlike `guard`,
            // which exits 2 on deny.
            0
        }
        "crush" | "antigravity" => {
            if flags.contains_key("tool") {
                eprintln!("ness hook: --tool is only valid for claude and codex");
                return 2;
            }
            match harness.as_str() {
                "crush" => hook::run_crush(p, &cwd, &manifest),
                "antigravity" => hook::run_antigravity(p, &cwd, &manifest),
                _ => unreachable!("outer arm admits only crush and antigravity"),
            }
        }
        other => {
            eprintln!(
                "ness hook: unsupported --harness '{other}' (expected claude, codex, crush, or antigravity)"
            );
            2
        }
    }
}

/// `ness guard --approved <reasons>`: the command-level prompt reasons the user
/// approved for the session, one per line (empty lines are ignored). Only
/// `shell::approvable` honors them, and only `guard` takes them: a hook has no
/// dialog, so nothing was approved. A policy that failed to load stays failed.
fn apply_approved(
    subcommand: &str,
    policy: &mut Result<Compiled, String>,
    flags: &HashMap<String, String>,
) {
    if subcommand != "guard" {
        return;
    }
    if let (Ok(c), Some(a)) = (policy.as_mut(), flags.get("approved")) {
        c.shell.approved = a.split('\n').filter(|s| !s.is_empty()).map(str::to_owned).collect();
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();

    if args.first().is_some_and(|a| a == "--version" || a == "-V") {
        println!("ness {}", env!("CARGO_PKG_VERSION"));
        std::process::exit(0);
    }
    if args.first().is_some_and(|a| a == "--help" || a == "-h") {
        print!("{USAGE}");
        std::process::exit(0);
    }

    let Some(subcommand) = args.first().cloned() else {
        eprint!("{USAGE}");
        std::process::exit(2);
    };

    match subcommand.as_str() {
        "help" => {
            print!("{USAGE}");
            std::process::exit(0);
        }
        "version" => {
            println!("ness {}", env!("CARGO_PKG_VERSION"));
            std::process::exit(0);
        }
        "policy" => {
            std::process::exit(policy_cmd::run(&args[1..]));
        }
        _ => {}
    }

    let flags = match parse_flags(&args[1..]) {
        Ok(flags) => flags,
        Err(err) => {
            eprintln!("ness: {err}");
            std::process::exit(2);
        }
    };

    // Fail closed: a load failure is a reason string that becomes a deny on
    // every verdict, emitted in each harness's native output shape. Never
    // panic here: an uncaught panic exits non-zero, which Claude treats as a
    // non-blocking hook error. That is why shell::classify catches its own panics.
    let mut policy = active::load();
    apply_approved(&subcommand, &mut policy, &flags);
    let p = policy.as_ref().map_err(String::as_str);

    let code = match subcommand.as_str() {
        "guard" => run_guard(p, &flags),
        "hook" => run_hook(p, &flags),
        other => {
            eprintln!("ness: unknown subcommand '{other}' (expected guard, hook, or policy)");
            2
        }
    };
    std::process::exit(code);
}

#[cfg(test)]
mod tests {
    use super::*;

    fn policy() -> Result<Compiled, String> {
        let text = include_str!("../tests/fixtures/policy.toml");
        policy_file::parse(text).and_then(|p| p.compile())
    }

    fn flags(approved: &str) -> HashMap<String, String> {
        HashMap::from([("approved".to_string(), approved.to_string())])
    }

    #[test]
    fn guard_splits_approved_reasons_on_newlines() {
        let mut p = policy();
        let reasons = "shell: guarded command: docker exec c ls\n\nshell: unrecognized command: ./t.sh\n";
        apply_approved("guard", &mut p, &flags(reasons));
        let approved = p.unwrap().shell.approved;
        assert_eq!(approved.len(), 2);
        assert!(approved.contains("shell: guarded command: docker exec c ls"));
        assert!(approved.contains("shell: unrecognized command: ./t.sh"));
    }

    #[test]
    fn hook_ignores_approved_reasons() {
        let mut p = policy();
        apply_approved("hook", &mut p, &flags("shell: guarded command: docker exec c ls"));
        assert!(p.unwrap().shell.approved.is_empty());
    }

    #[test]
    fn guard_without_approvals_and_failed_loads_are_left_alone() {
        let mut p = policy();
        apply_approved("guard", &mut p, &HashMap::new());
        assert!(p.unwrap().shell.approved.is_empty());
        let mut failed = Err("not applied".to_string());
        apply_approved("guard", &mut failed, &flags("shell: guarded command: x"));
        assert_eq!(failed.unwrap_err(), "not applied");
    }
}
