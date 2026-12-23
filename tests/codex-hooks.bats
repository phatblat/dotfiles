#!/usr/bin/env bats
# codex-hooks.bats - Codex-native hook compatibility checks

load helpers/setup

AUTO_FORMAT="$HOME/.codex/hooks/scripts/auto-format.sh"
AUDIT_TASK_COMPLETE="$HOME/.codex/hooks/scripts/audit-task-complete.sh"
CODEX_CONFIG="$HOME/.codex/config.toml"
CODEX_HOOKS="$HOME/.codex/hooks.json"

hook_input() {
    local command="$1"
    local cwd="${2:-$HOME}"

    jq -nc --arg command "$command" --arg cwd "$cwd" '{
    hook_event_name: "PreToolUse",
    tool_name: "apply_patch",
    tool_input: {command: $command},
    cwd: $cwd
  }'
}

@test "audit hook: is registered only in hooks.json" {
    run jq -e '
    .hooks.Stop[].hooks[]
    | select(.command == "bash '\''/Users/phatblat/.codex/hooks/scripts/audit-task-complete.sh'\''")
  ' "$CODEX_HOOKS"
    [ "$status" -eq 0 ]

    run grep -nE '^\[\[hooks\.' "$CODEX_CONFIG"
    [ "$status" -eq 1 ]
}

@test "audit hook: records the repository and current commit" {
    home="$BATS_TEST_TMPDIR/home"
    repo="$BATS_TEST_TMPDIR/repo"
    mkdir -p "$home/.codex" "$repo"
    git -C "$repo" init -q
    git -C "$repo" config user.email "test@example.com"
    git -C "$repo" config user.name "Test User"
    printf 'tracked\n' > "$repo/tracked.txt"
    git -C "$repo" add tracked.txt
    git -C "$repo" commit -qm "Initial commit"
    repo_root=$(/usr/bin/git -C "$repo" rev-parse --show-toplevel)
    commit=$(/usr/bin/git -C "$repo" rev-parse HEAD)

    run env HOME="$home" bash -c 'cd "$1" && "$2"' bash "$repo" "$AUDIT_TASK_COMPLETE"

    [ "$status" -eq 0 ]
    [ "$output" = "{}" ]
    line=$(<"$home/.codex/audit.log")
    timestamp=${line%% *}
    recorded_commit=${line##* commit=}
    [[ "$timestamp" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$ ]]
    [[ "$line" == "$timestamp CODEX_SESSION task_complete repo=$repo_root commit="* ]]
    [[ "$commit" == "$recorded_commit"* ]]
}

@test "codex hooks: security-guidance and warp handlers are disabled" {
    run env PYTHONPATH="$HOME/scripts" python3 - "$CODEX_CONFIG" << 'PY'
import sys

from codex_config import load

config = load(sys.argv[1])

states = config["hooks"]["state"]
prefixes = (
    "security-guidance@claude-plugins-official:",
    "warp@claude-code-warp:",
)
incompatible = {
    name: state
    for name, state in states.items()
    if name.startswith(prefixes) and state.get("enabled", True)
}
if incompatible:
    raise SystemExit(f"enabled incompatible hooks: {sorted(incompatible)}")
PY

    [ "$status" -eq 0 ]
}

@test "codex hooks: plugins with incompatible hook schemas are disabled" {
    # The plugin cache is gitignored, so it is absent on fresh checkouts and in
    # CI. Skip visibly there rather than passing on a scan of nothing.
    [ -d "$HOME/.codex/plugins/cache" ] || skip "no Codex plugin cache on this machine"

    run env PYTHONPATH="$HOME/scripts" python3 - "$CODEX_CONFIG" "$HOME" << 'PY'
import json
from pathlib import Path
import sys

from codex_config import load

config = load(sys.argv[1])

home = Path(sys.argv[2])
plugins = config.get("plugins", {})
# Discover every cached plugin hook config instead of pinning versioned
# paths. A pinned path (e.g. security-guidance/2.0.6) stops existing on the
# next plugin upgrade, which would silently skip the check rather than fail.
# Layout: cache/<marketplace>/<plugin>/<version>/hooks/hooks.json
cache = home / ".codex/plugins/cache"
hook_configs = sorted(cache.glob("*/*/*/hooks/hooks.json"))
if not hook_configs:
    raise SystemExit(f"plugin cache at {cache} holds no hook configs; layout may have changed")

enabled_incompatible = {}
for hooks_path in hook_configs:
    plugin = f"{hooks_path.parents[2].name}@{hooks_path.parents[3].name}"
    plugin_cfg = plugins.get(plugin)
    # A plugin with no [plugins.*] table is not enabled in Codex — the table
    # is what activates it. The cache is machine-local and lingers after
    # uninstall (e.g. context-mode was removed in c357a), so an absent entry
    # means "stale cache", not "enabled by default".
    if plugin_cfg is None:
        continue
    unknown_top_level = sorted(set(json.loads(hooks_path.read_text())) - {"hooks"})
    if unknown_top_level and plugin_cfg.get("enabled", True):
        enabled_incompatible[plugin] = unknown_top_level

if enabled_incompatible:
    raise SystemExit(f"enabled plugins with Codex-incompatible hook schemas: {enabled_incompatible}")
PY

    [ "$status" -eq 0 ]
}

@test "auto format: formats every existing file changed by apply_patch" {
    workdir="$BATS_TEST_TMPDIR/project"
    bindir="$BATS_TEST_TMPDIR/bin"
    log="$BATS_TEST_TMPDIR/prettier.log"
    mkdir -p "$workdir" "$bindir"
    printf '{}\n' > "$workdir/one.json"
    printf '{}\n' > "$workdir/two.json"
    printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$2" >>"$FORMAT_LOG"\n' > "$bindir/prettier"
    chmod +x "$bindir/prettier"
    patch=$'*** Begin Patch\n*** Update File: one.json\n@@\n-{}\n+{"one": true}\n*** Update File: two.json\n@@\n-{}\n+{"two": true}\n*** End Patch'
    input=$(hook_input "$patch" "$workdir")

    run env PATH="$bindir:$PATH" FORMAT_LOG="$log" bash -c 'printf "%s" "$1" | "$2"' bash "$input" "$AUTO_FORMAT"

    [ "$status" -eq 0 ]
    [ -z "$output" ]
    [ "$(wc -l < "$log" | tr -d ' ')" -eq 2 ]
    canonical_workdir="$(realpath "$workdir")"
    grep -Fx "$canonical_workdir/one.json" "$log"
    grep -Fx "$canonical_workdir/two.json" "$log"
}

@test "auto format: routes dotfiles edits to hk when invoked via symlink" {
    repo="$BATS_TEST_TMPDIR/dotfiles"
    fake_home="$BATS_TEST_TMPDIR/home"
    bindir="$BATS_TEST_TMPDIR/bin"
    hk_log="$BATS_TEST_TMPDIR/hk.log"
    prettier_log="$BATS_TEST_TMPDIR/prettier.log"
    mkdir -p "$repo/.codex/hooks/scripts" "$fake_home/.codex/hooks/scripts" "$bindir"
    git -C "$repo" init -q
    cp "$AUTO_FORMAT" "$repo/.codex/hooks/scripts/auto-format.sh"
    cp "$(dirname "$AUTO_FORMAT")/apply-patch-input.sh" "$repo/.codex/hooks/scripts/apply-patch-input.sh"
    chmod +x "$repo/.codex/hooks/scripts/auto-format.sh"
    ln -s "$repo/.codex/hooks/scripts/auto-format.sh" "$fake_home/.codex/hooks/scripts/auto-format.sh"

    printf '{}\n' > "$repo/sample.json"
    printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"$HK_LOG"\n' > "$bindir/hk"
    printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"$PRETTIER_LOG"\n' > "$bindir/prettier"
    chmod +x "$bindir/hk" "$bindir/prettier"

    patch=$'*** Begin Patch\n*** Update File: sample.json\n@@\n-{}\n+{"ok": true}\n*** End Patch'
    input=$(hook_input "$patch" "$repo")

    run env \
        HOME="$fake_home" \
        XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" \
        PATH="$bindir:$PATH" \
        HK_LOG="$hk_log" \
        PRETTIER_LOG="$prettier_log" \
        bash -c 'printf "%s" "$1" | "$2"' bash "$input" "$fake_home/.codex/hooks/scripts/auto-format.sh"

    [ "$status" -eq 0 ]
    [ -z "$output" ]
    [ ! -e "$prettier_log" ]
    canonical_repo="$(realpath "$repo")"
    grep -Fx -- "--cd $canonical_repo fix $canonical_repo/sample.json" "$hk_log"
}
