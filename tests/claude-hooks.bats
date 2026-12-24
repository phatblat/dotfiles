#!/usr/bin/env bats
# claude-hooks.bats - Claude hook configuration and behavior checks

load helpers/setup

ROOT="$BATS_TEST_DIRNAME/.."
CLAUDE_SETTINGS="$ROOT/.claude/settings.json"

@test "guards: ness PreToolUse handlers are fail-closed" {
    run jq -e '
      [.hooks.PreToolUse[].hooks[]
        | select(.command | contains("guard.sh"))]
      | all(.[  ]; .onFailure == "block" and .timeout == 3)
    ' "$CLAUDE_SETTINGS"
    [ "$status" -eq 0 ]
    [ "$output" = "true" ]
}

@test "guards: minimum version floor is configured" {
    run jq -e '.minimumVersion == "2.1.295"' "$CLAUDE_SETTINGS"
    [ "$status" -eq 0 ]
    [ "$output" = "true" ]
}

@test "guards: lifecycle and formatter handlers do not carry onFailure" {
    run jq -e '
      ([.hooks.PreToolUse[].hooks[] | select(.command | contains("guard.sh"))] | length) == 2
      and ([.hooks.PreToolUse[].hooks[]
        | select((.command +"") | test("guard.sh|pre-commit-format.sh") | not)
        | objects | select(.onFailure?) ] | length) == 0
      and ([.hooks.PostToolUse[].hooks[]
        | select((.command +"") | test("guard.sh|pre-commit-format.sh") | not)
        | objects | select(.onFailure?) ] | length) == 0
      and ([.hooks.Stop[].hooks[]
        | select((.command +"") | test("guard.sh|pre-commit-format.sh") | not)
        | objects | select(.onFailure?) ] | length) == 0
    ' "$CLAUDE_SETTINGS"
    [ "$status" -eq 0 ]
    [ "$output" = "true" ]
}

@test "parsers: inert on invalid git inputs" {
    run python3 - "$ROOT/.claude/hooks/scripts/commit_target.py" << 'PY'
import importlib.util
import os
import sys

spec = importlib.util.spec_from_file_location("commit_target", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
cwd = os.path.sep.join(["/base"])
assert module.commit_target("git status", cwd) is None
assert module.commit_target("git -C \"$dynamic\" commit", cwd) is None
assert module.commit_target("git -C only", cwd) is None
print("ok")
PY
    [ "$status" -eq 0 ]
    [ "$output" = "ok" ]
}

make_repo() {
    local repo="$1"
    git -C "$repo" init -q
    git -C "$repo" config user.email "test@example.com"
    git -C "$repo" config user.name "Test User"
    git -C "$repo" config commit.gpgsign false
    printf '1\n' > "$repo/idx"
    git -C "$repo" add idx
    git -C "$repo" commit -qm "init"
}

# A stub `hk` whose `run pre-commit --plan --json` reports $1 (fix|check).
stub_hk_plan() {
    local run_type="$1" bindir="$BATS_TEST_TMPDIR/hkbin"
    mkdir -p "$bindir"
    printf '#!/usr/bin/env bash\nprintf "%%s" '"'"'{"runType":"%s"}'"'"'\n' "$run_type" > "$bindir/hk"
    chmod +x "$bindir/hk"
    printf '%s' "$bindir"
}

stub_formatters() {
    local repo="$1"
    cat > "$repo/justfile" << EOF
format:
    @printf 'cwd=%s\n' "\$PWD" >> "$BATS_TEST_TMPDIR/format.log"
EOF
}



@test "commit format: plain git commit target runs locally" {
    stub_just_dir="$BATS_TEST_TMPDIR/stub-just"
    real_just="$(command -v just)"
    mkdir -p "$stub_just_dir"
    printf '#!/usr/bin/env bash\nif [ "$3" = format ]; then printf "cwd=%%s\\n" "$JUST_CWD" >> "$FORMAT_LOG"; exit 0; fi\nexec "%s" "$@"\n' "$real_just" > "$stub_just_dir/just"
    chmod +x "$stub_just_dir/just"
    left="$BATS_TEST_TMPDIR/left"; right="$BATS_TEST_TMPDIR/right"
    mkdir -p "$left" "$right"; make_repo "$left"; make_repo "$right"
    stub_formatters "$left"
    echo "$left extra" > "$left/extra_raw.tmp"
    echo "$left/^extra_raw.tmp$" > "$left/.gitignore"
    git -C "$left" add .gitignore extra_raw.tmp
    git -C "$left" commit -qm "extra"
    : > "$BATS_TEST_TMPDIR/format.log"
    printf '{"tool_input":{"command":"git commit"},"cwd":"%s"}\n' "$left" | env PATH="$stub_just_dir:$PATH" JUST_JUSTFILE="$left/justfile" JUST_CWD="$(realpath "$left")" FORMAT_LOG="$BATS_TEST_TMPDIR/format.log" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh"
    grep -q "^cwd=$(realpath "$left")" "$BATS_TEST_TMPDIR/format.log"
    ! git -C "$right" diff --name-only | grep -q .
}

@test "commit format: chained relative -C resolves from payload cwd" {
    stub_just_dir="$BATS_TEST_TMPDIR/stub-just"
    real_just="$(command -v just)"
    left="$BATS_TEST_TMPDIR/left"; right="$BATS_TEST_TMPDIR/outside"
    mkdir -p "$right/outer dir/inner repo"
    mkdir -p "$stub_just_dir"
    printf '#!/usr/bin/env bash\nif [ "$3" = format ]; then printf "cwd=%%s\\n" "$JUST_CWD" >> "$FORMAT_LOG"; exit 0; fi\nexec "%s" "$@"\n' "$real_just" > "$stub_just_dir/just"
    chmod +x "$stub_just_dir/just"
    make_repo "$right/outer dir/inner repo"
    stub_formatters "$right/outer dir/inner repo"
    git -C "$right" init -q >/dev/null 2>&1; git -C "$right" commit -qm extra >/dev/null 2>&1 || true
    : > "$BATS_TEST_TMPDIR/format.log"
    printf '{"tool_input":{"command":"git -C \\"outer dir\\" -C \\"inner repo\\" commit"},"cwd":"%s"}\n' "$right" | env PATH="$stub_just_dir:$PATH" JUST_JUSTFILE="$right/outer dir/inner repo/justfile" JUST_CWD="$(realpath "$right/outer dir/inner repo")" FORMAT_LOG="$BATS_TEST_TMPDIR/format.log" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh"
    grep -q "^cwd=$(realpath "$right/outer dir/inner repo")" "$BATS_TEST_TMPDIR/format.log"
}

@test "commit format: exits 0 without formatting when just --summary fails" {
    stub_just_dir="$BATS_TEST_TMPDIR/stub-just"
    mkdir -p "$stub_just_dir"
    cat > "$stub_just_dir/just" << 'EOF'
#!/usr/bin/env bash
for arg in "$@"; do
  if [ "$arg" = "--summary" ]; then exit 1; fi
done
printf 'unexpected format call\n' >> "$FORMAT_LOG"
exit 1
EOF
    chmod +x "$stub_just_dir/just"
    repo="$BATS_TEST_TMPDIR/broken-just"
    mkdir -p "$repo"
    make_repo "$repo"
    stub_formatters "$repo"
    : > "$BATS_TEST_TMPDIR/format.log"
    run bash -c 'printf '\''{"tool_input":{"command":"git commit"},"cwd":"%s"}\n'\'' "$1" | env PATH="$2:$PATH" FORMAT_LOG="$3" bash "$4/.claude/hooks/scripts/pre-commit-format.sh"' _ "$repo" "$stub_just_dir" "$BATS_TEST_TMPDIR/format.log" "$ROOT"
    [ "$status" -eq 0 ]
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
}

@test "commit format: dynamic git -C is inert" {
    left="$BATS_TEST_TMPDIR/left"; right="$BATS_TEST_TMPDIR/outside"
    mkdir -p "$right/left"; make_repo "$right/left"; make_repo "$right"
    : > "$BATS_TEST_TMPDIR/format.log"
    printf '{"tool_input":{"command":"git -C \"$dynamic\" commit"},"cwd":"%s"}\n' "$left" | env FORMAT_LOG="$BATS_TEST_TMPDIR/format.log" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh"
    true
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
}

@test "commit format: files with spaces in their path are staged after formatting" {
    repo="$BATS_TEST_TMPDIR/spaced"
    mkdir -p "$repo"; make_repo "$repo"
    printf 'a\n' > "$repo/my file.txt"
    git -C "$repo" add "my file.txt"
    git -C "$repo" commit -qm "add spaced file"
    cat > "$repo/justfile" << 'EOF'
format:
    @printf 'b\n' >> "my file.txt"
EOF
    printf '{"tool_input":{"command":"git commit"},"cwd":"%s"}\n' "$repo" | env XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh"
    git -C "$repo" diff --cached --name-only | grep -qxF "my file.txt"
}

@test "commit format: git status and prose are inert" {
    left="$BATS_TEST_TMPDIR/left"; right="$BATS_TEST_TMPDIR/outside"
    mkdir -p "$right/left"
    make_repo "$right/left"; make_repo "$right"
    : > "$BATS_TEST_TMPDIR/format.log"
    printf 'git status; # prose mentioning git commit' | \
      env FORMAT_LOG="$BATS_TEST_TMPDIR/format.log" \
      bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh"
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
}

@test "auto format: dotfiles checkout installs hk" {
    checkout="$BATS_TEST_TMPDIR/dotfiles"
    bindir="$BATS_TEST_TMPDIR/bin"
    log="$BATS_TEST_TMPDIR/hk.log"
    file="$checkout/payload.py"
    mkdir -p "$checkout/.claude/hooks/scripts" "$bindir"
    cp "$ROOT/.claude/hooks/scripts/auto-format.sh" "$checkout/.claude/hooks/scripts/"
    git -C "$checkout" init -q
    printf 'x\n' > "$file"
    printf '#!/usr/bin/env bash\nprintf "cwd=%%s args=%%s\\n" "$PWD" "$*" >> "%s"\n' "$log" > "$bindir/hk"
    chmod +x "$bindir/hk"
    env HOME="$checkout" PATH="$bindir:$PATH" bash "$checkout/.claude/hooks/scripts/auto-format.sh" \
      <<< "{\"tool_input\":{\"file_path\":\"$file\"}}"
    grep -q "^cwd=" "$log"
}

make_git_homedir() {
    git -C "$1" init -q
    git -C "$1" config user.email "test@example.com"
    git -C "$1" config user.name "Test User"
    git -C "$1" config commit.gpgsign false
}

@test "auto format: shared worktree file formats via hk and correct root" {
    hk_main="$BATS_TEST_TMPDIR/hk-main"
    linked="$BATS_TEST_TMPDIR/hk-wt"
    bindir="$BATS_TEST_TMPDIR/bin"
    log="$BATS_TEST_TMPDIR/hk.log"
    mkdir -p "$hk_main/.claude/hooks/scripts" "$bindir"
    cp "$ROOT/.claude/hooks/scripts/auto-format.sh" "$hk_main/.claude/hooks/scripts/"
    git -C "$hk_main" init -q
    git -C "$hk_main" config user.email "test@example.com"
    git -C "$hk_main" config user.name "Test User"
    git -C "$hk_main" config commit.gpgsign false
    git -C "$hk_main" commit -q --allow-empty -m init
    git -C "$hk_main" worktree add -q "$linked" -b topic
    mkdir -p "$linked/src"
    printf 'x\n' > "$linked/src/status.py"
    printf '#!/usr/bin/env bash\nprintf "cwd=%%s args=%%s\\n" "$PWD" "$*" >> "%s"\n' "$log" > "$bindir/hk"
    chmod +x "$bindir/hk"
    env HOME="$linked" PATH="$bindir:$PATH" bash "$hk_main/.claude/hooks/scripts/auto-format.sh" \
      <<< "{\"tool_input\":{\"file_path\":\"$linked/src/status.py\"}}"
    grep -Eq -- "--cd $(realpath "$linked") fix .*status\.py" "$log"
}


@test "auto format: ignored files bypass all formatting" {
    unrelated="$BATS_TEST_TMPDIR/home"
    mkdir -p "$unrelated"
    make_git_homedir "$unrelated"
    bindir="$BATS_TEST_TMPDIR/bin"
    mkdir -p "$bindir"
    log="$BATS_TEST_TMPDIR/ruff-ignore2.log"
    printf 'cache.py\n' > "$unrelated/.gitignore"
    printf 'x = 1\n' > "$unrelated/cache.py"
    printf '#!/usr/bin/env bash\nprintf "ruff args=%%s\\n" "$*" >> "%s"\n' "$log" > "$bindir/ruff"
    printf '#!/usr/bin/env bash\nprintf "hk args=%%s\\n" "$*" >> "%s"\n' "$log" > "$bindir/hk"
    chmod +x "$bindir/hk" "$bindir/ruff"
    env HOME="$unrelated" PATH="$bindir:$PATH" bash "$ROOT/.claude/hooks/scripts/auto-format.sh" \
      <<< "{\"tool_input\":{\"file_path\":\"$unrelated/cache.py\"}}"
    [ ! -s "$log" ]
}
@test "auto format: unrelated home project uses generic ruff" {
    unrelated="$BATS_TEST_TMPDIR/home"
    bindir="$BATS_TEST_TMPDIR/bin"
    log="$BATS_TEST_TMPDIR/ruff.log"
    hk_log="$BATS_TEST_TMPDIR/hk-fallback.log"
    mkdir -p "$unrelated" "$bindir"
    make_git_homedir "$unrelated"
    printf 'x = 1\n' > "$unrelated/stuff.py"
    git -C "$unrelated" add stuff.py
    : > "$log"; : > "$hk_log"
    printf '#!/usr/bin/env bash\nprintf "args=%%s\\n" "$*" >> "%s"\n' "$log" > "$bindir/ruff"
    printf '#!/usr/bin/env bash\nprintf "hk args=%%s\\n" "$*" >> "%s"\n' "$hk_log" > "$bindir/hk"
    chmod +x "$bindir/ruff" "$bindir/hk"
    env HOME="$unrelated" PATH="$bindir:$PATH" bash "$ROOT/.claude/hooks/scripts/auto-format.sh" \
      <<< "{\"tool_input\":{\"file_path\":\"$unrelated/stuff.py\"}}"
    grep -q 'args=format --quiet' "$log"
    [ ! -s "$hk_log" ]
}

@test "commit format: formatter output stays off hook stdout" {
    repo="$BATS_TEST_TMPDIR/noisy"
    mkdir -p "$repo"; make_repo "$repo"
    printf 'a\n' > "$repo/noisy.txt"
    git -C "$repo" add noisy.txt
    git -C "$repo" commit -qm "add file"
    cat > "$repo/justfile" << 'EOF'
format:
    @echo "formatter chatter"
    @printf 'b\n' >> noisy.txt
EOF
    out="$(printf '{"tool_input":{"command":"git commit"},"cwd":"%s"}\n' "$repo" | env XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh" 2>/dev/null)"
    [ "$out" = '{"systemMessage":"Auto-formatted and staged changed files before commit."}' ]
}

@test "commit format: short-circuits when unstaged diff is empty and hooks/pre-commit runs hk" {
    repo="$BATS_TEST_TMPDIR/hk-file-hook"
    mkdir -p "$repo"; make_repo "$repo"
    hook_path="$(git -C "$repo" rev-parse --git-path hooks/pre-commit)"
    [[ "$hook_path" = /* ]] || hook_path="$repo/$hook_path"
    mkdir -p "$(dirname "$hook_path")"
    printf '#!/usr/bin/env bash\nhk run pre-commit --from-hook\n' > "$hook_path"
    chmod +x "$hook_path"
    cat > "$repo/justfile" << EOF
format:
    @printf 'ran\n' >> "$BATS_TEST_TMPDIR/format.log"
EOF
    git -C "$repo" add justfile
    : > "$BATS_TEST_TMPDIR/format.log"
    payload="$(jq -nc --arg cmd "git -C \"$repo\" commit" --arg cwd "$BATS_TEST_TMPDIR" '{tool_input:{command:$cmd},cwd:$cwd}')"
    run env HOME="$ROOT" PATH="$(stub_hk_plan fix):$PATH" XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh" <<<"$payload"
    [ "$status" -eq 0 ]
    [ -z "$output" ]
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
    [ ! -e "$BATS_TEST_TMPDIR/state/flywheel/dotfiles/scaffolds.jsonl" ]
}

@test "commit format: short-circuits when unstaged diff is empty and config hook runs hk" {
    repo="$BATS_TEST_TMPDIR/hk-cfg-hook"
    mkdir -p "$repo"; make_repo "$repo"
    git -C "$repo" config --local hook.hk-pre-commit.command "mise x -- hk run pre-commit --from-hook"
    git -C "$repo" config --local hook.hk-pre-commit.event pre-commit
    cat > "$repo/justfile" << EOF
format:
    @printf 'ran\n' >> "$BATS_TEST_TMPDIR/format.log"
EOF
    git -C "$repo" add justfile
    : > "$BATS_TEST_TMPDIR/format.log"
    run bash -c 'printf '\''{"tool_input":{"command":"git commit"},"cwd":"%s"}\n'\'' "$1" | env HOME="$3" PATH="$4:$PATH" XDG_STATE_HOME="$2" bash "$3/.claude/hooks/scripts/pre-commit-format.sh"' _ "$repo" "$BATS_TEST_TMPDIR/state" "$ROOT" "$(stub_hk_plan fix)"
    [ "$status" -eq 0 ]
    [ -z "$output" ]
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
}

@test "commit format: runs full just format when unstaged tracked edits exist despite hk pre-commit hook" {
    repo="$BATS_TEST_TMPDIR/hk-partial"
    mkdir -p "$repo"; make_repo "$repo"
    hook_path="$(git -C "$repo" rev-parse --git-path hooks/pre-commit)"
    [[ "$hook_path" = /* ]] || hook_path="$repo/$hook_path"
    mkdir -p "$(dirname "$hook_path")"
    printf '#!/usr/bin/env bash\nhk run pre-commit --from-hook\n' > "$hook_path"
    chmod +x "$hook_path"
    printf 'unstaged\n' >> "$repo/idx"
    cat > "$repo/justfile" << EOF
format:
    @printf 'ran\n' >> "$BATS_TEST_TMPDIR/format.log"
    @printf 'formatted\n' >> idx
EOF
    : > "$BATS_TEST_TMPDIR/format.log"
    out="$(printf '{"tool_input":{"command":"git commit"},"cwd":"%s"}\n' "$repo" | env HOME="$ROOT" XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh" 2>/dev/null)"
    [ "$out" = '{"systemMessage":"Auto-formatted and staged changed files before commit."}' ]
    grep -qxF "ran" "$BATS_TEST_TMPDIR/format.log"
    git -C "$repo" diff --cached --name-only | grep -qxF "idx"
    grep -q '"claude-pre-commit-format"' "$BATS_TEST_TMPDIR/state/flywheel/dotfiles/scaffolds.jsonl"
}

# Sets up a repo whose config hook runs hk on pre-commit, with a justfile whose
# `format` appends to format.log, then runs the hook for command $1.
run_config_hook_case() {
    local command="$1" run_type="$2" event="${3:-pre-commit}" enabled="${4:-}"
    repo="$BATS_TEST_TMPDIR/hk-case"
    rm -rf "$repo"; mkdir -p "$repo"; make_repo "$repo"
    git -C "$repo" config --local hook.hk-pre-commit.command "mise x -- hk run pre-commit --from-hook"
    git -C "$repo" config --local hook.hk-pre-commit.event "$event"
    [ -z "$enabled" ] || git -C "$repo" config --local hook.hk-pre-commit.enabled "$enabled"
    cat > "$repo/justfile" << EOF
format:
    @printf 'ran\n' >> "$BATS_TEST_TMPDIR/format.log"
EOF
    git -C "$repo" add justfile
    : > "$BATS_TEST_TMPDIR/format.log"
    payload="$(jq -nc --arg cmd "$command" --arg cwd "$repo" '{tool_input:{command:$cmd},cwd:$cwd}')"
    run env HOME="$ROOT" PATH="$(stub_hk_plan "$run_type"):$PATH" XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh" <<<"$payload"
    [ "$status" -eq 0 ]
}

@test "commit format: still formats when the hk hook is not bound to pre-commit" {
    run_config_hook_case "git commit" fix pre-push
    grep -qxF "ran" "$BATS_TEST_TMPDIR/format.log"
}

@test "commit format: still formats when the hk hook is disabled" {
    run_config_hook_case "git commit" fix pre-commit false
    grep -qxF "ran" "$BATS_TEST_TMPDIR/format.log"
}

@test "commit format: still formats when hk would only check" {
    run_config_hook_case "git commit" check
    grep -qxF "ran" "$BATS_TEST_TMPDIR/format.log"
}

@test "commit format: still formats when the commit bypasses hooks" {
    for command in "git commit --no-verify" "git commit -nm msg" "HK=0 git commit"; do
        run_config_hook_case "$command" fix
        grep -qxF "ran" "$BATS_TEST_TMPDIR/format.log"
    done
}

@test "commit format: a -n inside a commit message is not a bypass" {
    run_config_hook_case 'git commit -m "-n"' fix
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
}

@test "commit format: formats when HK=0 is set in the hook environment" {
    run_config_hook_case "git commit" fix
    [ ! -s "$BATS_TEST_TMPDIR/format.log" ]
    payload="$(jq -nc --arg cwd "$repo" '{tool_input:{command:"git commit"},cwd:$cwd}')"
    run env HK=0 HOME="$ROOT" PATH="$(stub_hk_plan fix):$PATH" XDG_STATE_HOME="$BATS_TEST_TMPDIR/state" bash "$ROOT/.claude/hooks/scripts/pre-commit-format.sh" <<<"$payload"
    [ "$status" -eq 0 ]
    grep -qxF "ran" "$BATS_TEST_TMPDIR/format.log"
}

@test "permission denied: logs tool and first command word only" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash","tool_input":{"command":"fd --exec rm secret-arg"}}'
    [ "$status" -eq 0 ]
    [ -z "$output" ]
    grep -Eq 'DENY tool=Bash cmd=fd$' "$home/.claude/logs/permission-denied.log"
    ! grep -q 'secret-arg' "$home/.claude/logs/permission-denied.log"
}

@test "permission denied: env assignments are never logged" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash","tool_input":{"command":"TOKEN=abc123 curl example.com"}}'
    [ "$status" -eq 0 ]
    grep -Eq 'cmd=<env-assign>$' "$home/.claude/logs/permission-denied.log"
    ! grep -q 'abc123' "$home/.claude/logs/permission-denied.log"
}

@test "permission denied: tab and newline separated arguments are never logged" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash","tool_input":{"command":"/usr/bin/fd\tsecret-tab\ncat<<EOF"}}'
    [ "$status" -eq 0 ]
    [ "$(wc -l < "$home/.claude/logs/permission-denied.log")" -eq 1 ]
    grep -Eq 'DENY tool=Bash cmd=fd$' "$home/.claude/logs/permission-denied.log"
    ! grep -Eq 'secret-tab|EOF' "$home/.claude/logs/permission-denied.log"
}

@test "permission denied: redirect targets joined to the command are never logged" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash","tool_input":{"command":"cat</Users/me/.ssh/id_rsa"}}'
    [ "$status" -eq 0 ]
    grep -Eq 'DENY tool=Bash cmd=<other>$' "$home/.claude/logs/permission-denied.log"
    ! grep -q 'id_rsa' "$home/.claude/logs/permission-denied.log"
}

@test "permission denied: quoted command paths are never logged" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash","tool_input":{"command":"\"/Users/me/secret proj/bin/tool\" --flag s3cr3t"}}'
    [ "$status" -eq 0 ]
    grep -Eq 'DENY tool=Bash cmd=<other>$' "$home/.claude/logs/permission-denied.log"
    ! grep -q 'secret' "$home/.claude/logs/permission-denied.log"
}

@test "permission denied: newline in tool name cannot forge a record" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash\n[2026-01-01 00:00:00] DENY tool=Forged cmd=rm","tool_input":{"command":"ls"}}'
    [ "$status" -eq 0 ]
    [ "$(wc -l < "$home/.claude/logs/permission-denied.log")" -eq 1 ]
    grep -Eq 'cmd=ls$' "$home/.claude/logs/permission-denied.log"
}

@test "permission denied: fails open on malformed JSON and when jq is absent" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" <<<'not-json'
    [ "$status" -eq 0 ]
    grep -Eq 'DENY tool=unknown cmd=-$' "$home/.claude/logs/permission-denied.log"

    home_no_jq="$BATS_TEST_TMPDIR/home-no-jq"
    no_jq="$BATS_TEST_TMPDIR/no-jq"
    mkdir -p "$home_no_jq" "$no_jq"
    run env HOME="$home_no_jq" PATH="$no_jq" /bin/bash "$ROOT/.claude/hooks/scripts/permission-denied.sh" \
        <<<'{"tool_name":"Bash","tool_input":{"command":"ls"}}'
    [ "$status" -eq 0 ]
    [ ! -e "$home_no_jq/.claude/logs/permission-denied.log" ]
}

@test "posttooluse failure: newline in tool name cannot forge a record" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/posttooluse-failure.sh" \
        <<<'{"tool_name":"Bash\n[2026-01-01 00:00:00] FAIL tool=Forged error=x","error":"boom"}'
    [ "$status" -eq 0 ]
    [ "$(wc -l < "$home/.claude/logs/tool-failures.log")" -eq 1 ]
    grep -Eq 'error=boom$' "$home/.claude/logs/tool-failures.log"
}

@test "posttooluse failure: fails open on malformed JSON and when jq is absent" {
    home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$home"
    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/posttooluse-failure.sh" \
        <<<'{"tool_name":"Bash","error":"line1\nline2"}'
    [ "$status" -eq 0 ]
    [ "$(wc -l < "$home/.claude/logs/tool-failures.log")" -eq 1 ]
    grep -Fq 'FAIL tool=Bash error=line1 line2' "$home/.claude/logs/tool-failures.log"

    run env HOME="$home" bash "$ROOT/.claude/hooks/scripts/posttooluse-failure.sh" <<<'not-json'
    [ "$status" -eq 0 ]
    grep -Fq 'FAIL tool=unknown error=no details' "$home/.claude/logs/tool-failures.log"

    home_no_jq="$BATS_TEST_TMPDIR/home-no-jq"
    no_jq="$BATS_TEST_TMPDIR/no-jq"
    mkdir -p "$home_no_jq" "$no_jq"
    run env HOME="$home_no_jq" PATH="$no_jq" /bin/bash "$ROOT/.claude/hooks/scripts/posttooluse-failure.sh" \
        <<<'{"tool_name":"Bash","error":"boom"}'
    [ "$status" -eq 0 ]
    [ ! -e "$home_no_jq/.claude/logs/tool-failures.log" ]
}
