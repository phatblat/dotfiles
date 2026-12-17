#!/usr/bin/env bash
set -euo pipefail

# Run `just format` before git commit — but only in the repository the command
# actually targets, never the hook's own checkout.
#
# settings.json runs this only for `Bash(git commit*)` and `Bash(git -C * commit*)`;
# the command gate below is a second layer for commit forms those `if` filters miss.
input="$(cat)"
if ! command -v jq >/dev/null; then
  # Fail open: a formatter must never block commits when jq is unavailable.
  exit 0
fi
cmd="$(jq -r '.tool_input.command // ""' <<<"$input" || printf '')"
payload_cwd="$(jq -r '.cwd // ""' <<<"$input" || printf '')"
[ -n "$payload_cwd" ] || payload_cwd="$PWD"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script_dir="$(realpath "$script_dir")"
target="$(python3 "$script_dir/commit_target.py" "$cmd" "$payload_cwd")" || target=""
[ -n "$target" ] || exit 0

# Only stages files that formatting actually changed — preserves partial staging.
# Uses git hash-object to compare content before/after, handling spaces in paths.
#
# No `declare -A` here. macOS ships bash 3.2, which has no associative arrays,
# and settings.json invokes this as `bash <script>` rather than through the
# shebang — so a bash 4 builtin makes the hook fail closed and block every
# commit instead of formatting anything. Snapshot lines are "<path> <hash>",
# and a path is recognized as changed when its line is absent from the earlier
# snapshot; git hashes never contain spaces, so paths that do still round-trip.

repo_root="$(git -C "$target" rev-parse --show-toplevel 2>/dev/null || printf '')"
[ -n "$repo_root" ] || exit 0
[ -f "$repo_root/justfile" ] || exit 0

# True when git's pre-commit hook invokes hk for this commit: a config hook bound
# to the pre-commit event (and not disabled) or an executable hooks/pre-commit
# naming hk. Anything unverifiable returns false so the caller formats itself.
hk_hook_is_installed() {
  local root="$1"
  local hook_cmd hook_path
  hook_cmd="$(git -C "$root" config --get hook.hk-pre-commit.command 2>/dev/null || printf '')"
  if [[ -n $hook_cmd ]] && grep -qw hk <<<"$hook_cmd"; then
    grep -qx pre-commit <<<"$(git -C "$root" config --get-all hook.hk-pre-commit.event 2>/dev/null || printf '')" || return 1
    [[ "$(git -C "$root" config --get hook.hk-pre-commit.enabled 2>/dev/null || printf true)" != false ]]
    return
  fi
  hook_path="$(git -C "$root" rev-parse --git-path hooks/pre-commit 2>/dev/null || printf '')"
  if [[ -n $hook_path && $hook_path != /* ]]; then
    hook_path="$root/$hook_path"
  fi
  [[ -x $hook_path ]] && grep -qw hk "$hook_path" 2>/dev/null
}

# hk resolves hk.pkl, git config, env, and profiles; only `fix` runs rewrite
# staged files, so a `check` plan must not stand in for `just format`.
hk_pre_commit_fixes() {
  local root="$1"
  command -v hk >/dev/null 2>&1 || return 1
  (cd "$root" && hk run pre-commit --plan --json 2>/dev/null) | jq -e '.runType == "fix"' >/dev/null 2>&1
}

has_hk_pre_commit_hook() {
  local root="$1"
  [ "${HK:-1}" != "0" ] || return 1
  ! python3 "$script_dir/commit_target.py" --skips-hooks "$cmd" || return 1
  hk_hook_is_installed "$root" || return 1
  hk_pre_commit_fixes "$root"
}

# When there are no unstaged tracked edits needing partial-stage protection and
# git's own pre-commit hook already invokes hk, let git commit format staged
# files once rather than running repo-wide `just format` twice.
if [[ -z "$(git -C "$repo_root" diff --name-only 2>/dev/null)" ]] && has_hk_pre_commit_hook "$repo_root"; then
  exit 0
fi

if ! recipes="$(just --justfile "$repo_root/justfile" --summary 2>/dev/null)"; then
  echo "pre-commit-format: skipping format; 'just --summary' failed in $repo_root" >&2
  exit 0
fi
printf '%s\n' "$recipes" | tr ' ' '\n' | grep -qx format || exit 0

snapshot() {
  local root="$1"
  git -C "$root" diff --name-only | while IFS= read -r f; do
    [[ -f "$root/$f" ]] && printf '%s %s\n' "$f" "$(git -C "$root" hash-object "$root/$f")"
  done
  return 0
}

before="$(snapshot "$repo_root")"

just --justfile "$repo_root/justfile" format >&2

staged=0
while IFS= read -r line; do
  [[ -n $line ]] || continue
  path="${line% *}"
  if ! printf '%s\n' "$before" | grep -qxF -- "$line"; then
    git -C "$repo_root" add -- "$path"
    staged=1
  fi
done <<<"$(snapshot "$repo_root")"

if [[ $staged -eq 1 ]]; then
  if [[ -f "$HOME/scripts/flywheel-record.py" ]]; then
    python3 "$HOME/scripts/flywheel-record.py" scaffold \
      --scaffold claude-pre-commit-format \
      --harness claude \
      --detail "staged=1" >/dev/null 2>&1 || true
  fi
  echo '{"systemMessage":"Auto-formatted and staged changed files before commit."}'
fi
