#!/usr/bin/env bats
# claude-read-denies.bats - Credential read-deny parity for Claude and Codex

load helpers/setup

ROOT="$BATS_TEST_DIRNAME/.."
CLAUDE_SETTINGS="$ROOT/.claude/settings.json"
CLAUDE_LOCAL_SETTINGS="$ROOT/.claude/settings.local.json"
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

@test "claude settings: Bash allows do not bypass Read denies" {
    run python3 - "$CLAUDE_SETTINGS" "$CLAUDE_LOCAL_SETTINGS" << 'PY'
import json
from pathlib import Path
import re
import sys

# Tools that print arbitrary file contents (or diffs of them) when given a
# path, so any allow for them lets Bash read what Read(...) denies.
forbidden_readers = {"cmp", "prettier", "ruff", "shellcheck", "shfmt", "tr"}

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
git_diff_probes = [
    "git diff /etc/hosts ~/.ssh/id_rsa",
    "git diff --no-index /etc/hosts ~/.ssh/id_rsa",
    "git -C /tmp diff --no-index /etc/hosts ~/.ssh/id_rsa",
    "git --no-pager diff /etc/hosts ~/.ssh/id_rsa",
    "git -c core.pager=cat diff /etc/hosts ~/.ssh/id_rsa",
]
reader_probes = [f"{reader} ~/.ssh/id_rsa" for reader in sorted(forbidden_readers)]


def bash_rule(entry):
    """Return the command pattern of a Bash allow, or None for other tools."""
    if entry == "Bash":
        return "*"
    if entry.startswith("Bash(") and entry.endswith(")"):
        return entry[len("Bash(") : -1]
    return None


def matcher(rule):
    """Compile a Claude Bash rule; `cmd:*` is a prefix match, `*` any text."""
    if rule.endswith(":*"):
        rule = rule[:-2] + "*"
    return re.compile(".*".join(re.escape(part) for part in rule.split("*")))


failures = []
for path in map(Path, sys.argv[1:]):
    if path.name == "settings.local.json" and not path.exists():
        continue
    settings = json.loads(path.read_text())
    for entry in settings.get("permissions", {}).get("allow", []):
        rule = bash_rule(entry)
        if rule is None:
            continue
        pattern = matcher(rule)
        word = re.split(r"[\s:*]", rule, maxsplit=1)[0].rsplit("/", 1)[-1]
        if word in forbidden_readers or any(
            pattern.fullmatch(probe) for probe in reader_probes
        ):
            failures.append(f"{path.name}: file-reader allow {entry}")
        if entry in safe_git_diff_allows:
            continue
        prefix = rule.split("*", 1)[0].strip().rstrip(":").strip()
        if (
            rule.startswith("git diff")
            or ("*" in rule and "git diff".startswith(prefix))
            or any(pattern.fullmatch(probe) for probe in git_diff_probes)
        ):
            failures.append(f"{path.name}: broad git diff allow {entry}")

if failures:
    raise SystemExit(f"Bash allows bypass Read denies: {failures}")
PY
    [ "$status" -eq 0 ]
}

@test "codex config: workspace-hardened permission profile denies credential reads" {
    run env PYTHONPATH="$ROOT/scripts" python3 - "$CODEX_CONFIG" "$AGENT_HARNESSES" << 'PY'
import fnmatch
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
# An ancestor directory or a glob covering hosts.yml denies it just the same.
codex_exempt_home = {"~/.config/gh/hosts.yml"}


def covers(rule, target):
    base = rule.rstrip("/")
    while base.endswith(("/**", "/*")):
        base = base.rsplit("/", 1)[0]
    return (
        target == base
        or target.startswith(base + "/")
        or fnmatch.fnmatchcase(target, rule)
    )


leaked_exempt = sorted(
    f"{rule} covers {target}"
    for rule, access in fs.items()
    if access == "deny"
    for target in codex_exempt_home
    if covers(rule, target)
)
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
    "**/*kubeconfig*",
    "**/.env",
    "**/.env.*",
    "**/.htpasswd",
    "**/.npmrc",
    "**/id_ecdsa",
    "**/id_ed25519",
    "**/id_rsa",
}
missing_ws = sorted(p for p in required_workspace if ws_fs.get(p) != "deny")
if missing_home or missing_ws:
    raise SystemExit(
        f"Missing Codex deny rules: home={missing_home}, workspace={missing_ws}"
    )
PY
    [ "$status" -eq 0 ]
}

@test "claude settings: destructive git branch/tag/push/worktree forms ask" {
    run python3 - "$CLAUDE_SETTINGS" << 'PY'
import json
import sys

asks = set(json.load(open(sys.argv[1]))["permissions"]["ask"])
bases = [
    "git push * --delete*", "git push --delete*", "git push * :**", "git push :**",
    "git push * --mirror*", "git push --mirror*",
    "git push * --force-with-lease*", "git push --force-with-lease*",
    "git branch * -D*", "git branch -D*",
    "git branch * -M*", "git branch -M*", "git branch * -C*", "git branch -C*",
    "git checkout * -f*", "git checkout -f*", "git checkout -B *",
    "git switch * -C *", "git switch -C *", "git switch --discard-changes*",
    "git tag * -d *", "git tag -d *",
    "git worktree remove * --force*", "git worktree remove --force*",
]
required = {f"Bash({b})" for b in bases}
required |= {f"Bash({b.replace('git ', 'git -C * ', 1)})" for b in bases}
missing = sorted(required - asks)
if missing:
    raise SystemExit(f"Missing destructive git ask rules: {missing}")

# Behavior: each destructive command must be matched by some ask rule.
# Claude's Bash(...) patterns are whole-string globs where * spans anything.
import re

def matches(rule, command):
    inner = rule[len("Bash("):-1]
    regex = "".join(".*" if c == "*" else re.escape(c) for c in inner)
    return re.fullmatch(regex, command) is not None

commands = [
    "git push :old-branch", "git push origin :old-branch",
    "git -C /repo push :old-branch", "git -C /repo push origin :old-branch",
    "git branch -M renamed", "git branch -M old new",
    "git branch -C old new", "git branch -C copy",
    "git -C /repo branch -M old new", "git -C /repo branch -C old new",
]
unmatched = [c for c in commands if not any(matches(r, c) for r in asks)]
if unmatched:
    raise SystemExit(f"No ask rule matches: {unmatched}")
PY
    [ "$status" -eq 0 ]
}
