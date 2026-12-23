#!/usr/bin/env bats
# claude-read-denies.bats - Credential read-deny parity for Claude and Codex

load helpers/setup

ROOT="$BATS_TEST_DIRNAME/.."
CLAUDE_SETTINGS="$ROOT/.claude/settings.json"
CODEX_CONFIG="$ROOT/.codex/config.toml"
AGENT_HARNESSES="$ROOT/scripts/agent-harnesses.py"

@test "claude settings: Read(...) denies cover OPENCODE_READ_DENY_PATTERNS and service*.json" {
    run env PYTHONPATH="$ROOT/scripts" python3 - "$CLAUDE_SETTINGS" "$AGENT_HARNESSES" << 'PY'
import importlib.util
import json
from pathlib import Path
import sys

settings = json.loads(Path(sys.argv[1]).read_text())
denies = settings.get("permissions", {}).get("deny", [])
read_denies = [entry for entry in denies if entry.startswith("Read(")]

if read_denies != sorted(read_denies):
    raise SystemExit("Claude permissions.deny Read(...) entries are not sorted")
if len(read_denies) != len(set(read_denies)):
    raise SystemExit("Claude permissions.deny Read(...) entries contain duplicates")

spec = importlib.util.spec_from_file_location("agent_harnesses", sys.argv[2])
module = importlib.util.module_from_spec(spec)
assert spec is not None and spec.loader is not None
spec.loader.exec_module(module)

required = set(module.OPENCODE_READ_DENY_PATTERNS) | {
    "~/.local/state/opencode/service*.json",
    "~/.grok/auth.json",
    "~/.grok/mcp_credentials.json",
    "**/.htpasswd",
    "**/.npmrc",
    "**/*.jks",
    "**/*.p12",
    "**/*.pfx",
}
missing = sorted(
    pattern for pattern in required if f"Read({pattern})" not in read_denies
)
if missing:
    raise SystemExit(f"Missing Claude Read(...) denies: {missing}")

allows = set(settings.get("permissions", {}).get("allow", []))
forbidden_allows = {
    "Bash(tr:*)",
    "Bash(cmp:*)",
    "Bash(shfmt:*)",
    "Bash(shellcheck:*)",
    "Bash(ruff:*)",
    "Bash(prettier:*)",
}
leaked = sorted(forbidden_allows & allows)
if leaked:
    raise SystemExit(f"File-reader Bash allows bypass Read denies: {leaked}")

# Any broader `git diff` allow (e.g. `Bash(git diff:*)`) also matches the
# implicit --no-index form on outside-repo paths, so only exact no-path forms
# may be auto-allowed.
safe_git_diff_allows = {
    "Bash(git diff)",
    "Bash(git diff --cached)",
    "Bash(git diff --name-only)",
    "Bash(git diff --staged)",
    "Bash(git diff --stat)",
}
broad_git_diff = sorted(
    entry
    for entry in allows
    if entry.startswith("Bash(git diff") and entry not in safe_git_diff_allows
)
if broad_git_diff:
    raise SystemExit(f"Broad git diff Bash allows bypass Read denies: {broad_git_diff}")

asks = set(settings.get("permissions", {}).get("ask", []))
required_asks = {
    "Bash(git diff --no-index*)",
    "Bash(git diff *--no-index*)",
    "Bash(git -C * diff --no-index*)",
    "Bash(git -C * diff *--no-index*)",
}
missing_asks = sorted(required_asks - asks)
if missing_asks:
    raise SystemExit(f"Missing git diff --no-index ask rules: {missing_asks}")
PY
    [ "$status" -eq 0 ]
}

@test "codex config: workspace-hardened permission profile denies credential reads" {
    run env PYTHONPATH="$ROOT/scripts" python3 - "$CODEX_CONFIG" "$AGENT_HARNESSES" << 'PY'
import importlib.util
import sys

from codex_config import load

config = load(sys.argv[1])
if "sandbox_mode" in config:
    raise SystemExit("sandbox_mode overrides default_permissions in Codex; remove it")
if config.get("default_permissions") != "workspace-hardened":
    raise SystemExit(
        f"expected default_permissions='workspace-hardened', got {config.get('default_permissions')!r}"
    )

profile = config.get("permissions", {}).get("workspace-hardened", {})
if profile.get("extends") != ":workspace":
    raise SystemExit(f"expected extends=':workspace', got {profile.get('extends')!r}")

fs = profile.get("filesystem", {})
ws_fs = fs.get(":workspace_roots", {})

spec = importlib.util.spec_from_file_location("agent_harnesses", sys.argv[2])
module = importlib.util.module_from_spec(spec)
assert spec is not None and spec.loader is not None
spec.loader.exec_module(module)

# Codex enforces these denies in the Seatbelt profile wrapping every sandboxed
# subprocess, not only its file tool. gh hard-fails on every command when it
# cannot open hosts.yml (even with GH_TOKEN set), so Codex must not deny it.
codex_exempt_home = {"~/.config/gh/hosts.yml"}
leaked_exempt = sorted(p for p in codex_exempt_home if p in fs)
if leaked_exempt:
    raise SystemExit(f"Codex denies break sandboxed subprocesses: {leaked_exempt}")

# Workspace-relative globs (`**/...`) are enforced through ":workspace_roots"
# and checked against required_workspace below, not against the home paths.
required_home = {
    p
    for p in module.OPENCODE_READ_DENY_PATTERNS
    if not p.startswith("**/") and p not in codex_exempt_home
} | {
    "~/.local/state/opencode/service*.json",
    "~/.grok/auth.json",
    "~/.grok/mcp_credentials.json",
}
missing_home = []
for pattern in sorted(required_home):
    subtree = pattern[:-3] if pattern.endswith("/**") else pattern
    if fs.get(pattern) != "deny" and fs.get(subtree) != "deny":
        missing_home.append(pattern)

required_workspace = {
    "**/*.jks",
    "**/*.key",
    "**/*.p12",
    "**/*.pem",
    "**/*.pfx",
    # Narrower than the shared `**/*kubeconfig*`: Codex cannot re-allow a path
    # under a deny glob, and that glob also denies reading the tracked ness
    # case .config/ness/cases/074-deny-protected-write-kubeconfig.json.
    "**/*kubeconfig",
    "**/*kubeconfig*.yaml",
    "**/*kubeconfig*.yml",
    "**/kubeconfig*",
    "**/.env",
    "**/.env.*",
    "**/.htpasswd",
    "**/.npmrc",
    "**/id_ecdsa",
    "**/id_ed25519",
    "**/id_rsa",
}
missing_ws = sorted(p for p in required_workspace if ws_fs.get(p) != "deny")
if "**/*kubeconfig*" in ws_fs:
    raise SystemExit("Codex `**/*kubeconfig*` deny blocks reading tracked ness case 074")
if missing_home or missing_ws:
    raise SystemExit(
        f"Missing Codex deny rules: home={missing_home}, workspace={missing_ws}"
    )
PY
    [ "$status" -eq 0 ]
}
