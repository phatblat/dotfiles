//! Path helpers shared by `policy` and `manifest`.
//!
//! `ness` is installed once to `~/.local/bin/ness`, independent of any
//! checkout. `scripts/agent-harnesses.py` instead roots itself at its own
//! checkout, two levels up from `scripts/`, which is how it stays correct
//! when run from a linked git worktree of the same repo. A compiled binary
//! has no script location to derive a root from, so `find_root` reproduces
//! the same intent — "which checkout is this invocation talking about" —
//! by walking up from the current working directory looking for a
//! `.agents/harness` marker directory, falling back to `$HOME` when none is
//! found. This generalizes rather than narrows the Python behavior: it is
//! worktree-aware from any subdirectory, not only from the two fixed levels
//! above the script file.

use std::path::{Component, Path, PathBuf};

pub fn home_dir() -> PathBuf {
    match std::env::var("HOME") {
        Ok(home) if !home.is_empty() => PathBuf::from(home),
        _ => PathBuf::from("/"),
    }
}

fn process_cwd() -> PathBuf {
    std::env::current_dir().unwrap_or_else(|_| home_dir())
}

/// The dotfiles checkout root for this invocation. See module docs.
pub fn find_root() -> PathBuf {
    let mut dir = process_cwd();
    loop {
        if dir.join(".agents").join("harness").is_dir() {
            return dir;
        }
        match dir.parent() {
            Some(parent) => dir = parent.to_path_buf(),
            None => return home_dir(),
        }
    }
}

fn expand_tilde(path: &str, home: &Path) -> PathBuf {
    if path == "~" {
        return home.to_path_buf();
    }
    if let Some(rest) = path.strip_prefix("~/") {
        return home.join(rest);
    }
    PathBuf::from(path)
}

/// Resolve `.` and `..` textually, without touching the filesystem.
/// Used as a fallback when `canonicalize()` fails (path doesn't exist yet).
fn lexical_normalize(path: &Path) -> PathBuf {
    let mut result = PathBuf::new();
    for component in path.components() {
        match component {
            Component::CurDir => {}
            Component::ParentDir => {
                // At an already-empty/root result, `pop` is a no-op, which
                // clamps `..` at the root exactly like `Path.resolve()` does.
                result.pop();
            }
            other => result.push(other.as_os_str()),
        }
    }
    result
}

/// Port of `normalize_path_for_matching` (`.agents/harness/hooks/safety.py:236-241`).
/// Relative paths resolve against the real process cwd (not `find_root()`):
/// that mirrors Python's `Path(expanded).resolve()`, which always resolves
/// against `os.getcwd()`, never against the guard's `--cwd` argument (that
/// argument is only used by `main_branch_commit_warning`'s git calls).
///
/// Unlike Python's `re` module where `$` matches before a trailing `\n`,
/// Rust regex `$` matches only at true end-of-string, so we strip trailing
/// newlines to maintain parity with Python's PROTECTED_PATHS behavior.
pub fn normalize_str(path: &str) -> String {
    normalize_str_in_cwd(path, "")
}

/// Like `normalize_str`, but resolves relative paths against `cwd` when
/// non-empty (falling back to `process_cwd()`). Prevents relative-path write
/// and read bypasses when a harness invokes `ness` from a different cwd than
/// the session's active directory.
pub fn normalize_str_in_cwd(path: &str, cwd: &str) -> String {
    if path.is_empty() {
        return String::new();
    }
    // Strip trailing newlines to match Python regex $ anchor behavior
    let path = path.trim_end_matches('\n');
    if path.is_empty() {
        return String::new();
    }
    let home = home_dir();
    let expanded = expand_tilde(path, &home);
    let absolute = if expanded.is_absolute() {
        expanded
    } else if !cwd.is_empty() {
        let base = expand_tilde(cwd, &home);
        let base_abs = if base.is_absolute() {
            base
        } else {
            process_cwd().join(base)
        };
        base_abs.join(expanded)
    } else {
        process_cwd().join(expanded)
    };

    // Use filesystem resolution to follow symlinks, matching Python's
    // Path.resolve() behavior. Fall back to lexical normalization only
    // when the path doesn't exist yet (e.g., Write tool creating a new file).
    match absolute.canonicalize() {
        Ok(canonical) => canonical.to_string_lossy().into_owned(),
        Err(_) => lexical_normalize(&absolute).to_string_lossy().into_owned(),
    }
}

/// `normalize_str` without the filesystem step: tilde expansion plus lexical
/// `.`/`..` resolution only. For invariants about what a policy *text*
/// covers (`REQUIRED_PROTECTED_PATHS`): following a symlink that happens to
/// exist (a user who installed `~/.local/bin/ness` as a link into a build
/// tree) would turn a property of the policy into a property of the disk.
///
/// The floor check assumes the required `[control_plane]` entries match on
/// the path's *ending* (`/.config/ness/policy.toml(?![\w.-])`), so the
/// `$HOME` prefix this expands to is irrelevant to the match; every
/// required path therefore starts with `~/`.
pub fn normalize_lexical(path: &str) -> String {
    debug_assert!(
        path.starts_with("~/"),
        "required protected paths are home-relative: {path}"
    );
    lexical_normalize(&expand_tilde(path, &home_dir()))
        .to_string_lossy()
        .into_owned()
}

/// `~/.config/ness/policy.toml`: the one place the guard reads policy from.
pub fn policy_path() -> PathBuf {
    home_dir().join(".config").join("ness").join("policy.toml")
}

/// `~/.config/ness/cases/`: guard cases, agent-writable.
pub fn cases_dir() -> PathBuf {
    home_dir().join(".config").join("ness").join("cases")
}

/// `~/.local/state/ness/applied.json`: hashes recorded by the last human apply.
pub fn applied_path() -> PathBuf {
    home_dir()
        .join(".local")
        .join("state")
        .join("ness")
        .join("applied.json")
}

/// Canonicalize the deepest existing ancestor of an absolute path and
/// re-append the non-existent tail. Returns None if the path is not absolute,
/// contains `..`, or the deepest existing ancestor cannot be canonicalized.
pub fn canonicalize_existing_prefix(path: &Path) -> Option<PathBuf> {
    if !path.is_absolute() {
        return None;
    }
    for c in path.components() {
        if matches!(c, Component::ParentDir) {
            return None;
        }
    }
    let mut existing = path.to_path_buf();
    let mut tail: Vec<std::ffi::OsString> = Vec::new();
    loop {
        match std::fs::symlink_metadata(&existing) {
            Ok(_) => break,
            Err(_) => {
                if let Some(parent) = existing.parent() {
                    if let Some(name) = existing.file_name() {
                        tail.push(name.to_os_string());
                        existing = parent.to_path_buf();
                        continue;
                    }
                }
                return None;
            }
        }
    }
    let canon = std::fs::canonicalize(&existing).ok()?;
    let mut result = canon;
    tail.reverse();
    for t in tail {
        result = result.join(t);
    }
    Some(result)
}
