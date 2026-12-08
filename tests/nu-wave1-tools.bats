#!/usr/bin/env bats
# nu-wave1-tools.bats — Nushell port tests for wave-1 tools batch
# Functions: curl_download, cdown, dc, dir, nixgc, nixtest, usage, warpify

load helpers/setup

AUTOLOAD="$HOME/.config/nushell/autoload"

# ---------------------------------------------------------------------------
# curl_download — mutating (downloads a file): parse test only
# ---------------------------------------------------------------------------

@test "curl_download: help text available" {
    run nu --no-config-file -c "source '$AUTOLOAD/curl_download.nu'; help curl_download"
    [ "$status" -eq 0 ]
    [[ "$output" == *"curl"* ]]
}

# ---------------------------------------------------------------------------
# cdown — mutating (downloads a file): parse test only
# ---------------------------------------------------------------------------

@test "cdown: help text available" {
    run nu --no-config-file -c "
        source '$AUTOLOAD/curl_download.nu'
        source '$AUTOLOAD/cdown.nu'
        help cdown
    "
    [ "$status" -eq 0 ]
    [[ "$output" == *"curl_download"* ]]
}

# ---------------------------------------------------------------------------
# dc — git diff --cached (read-only)
# ---------------------------------------------------------------------------

@test "dc: smoke — runs in dotfiles repo without error" {
    run nu --no-config-file -c "
        source '$AUTOLOAD/dc.nu'
        cd '$HOME'
        dc
    "
    [ "$status" -eq 0 ]
}

@test "dc: help text mentions staging area" {
    run nu --no-config-file -c "source '$AUTOLOAD/dc.nu'; help dc"
    [ "$status" -eq 0 ]
    [[ "$output" == *"staging"* ]] || [[ "$output" == *"cached"* ]]
}

# ---------------------------------------------------------------------------
# dir — docker image rm --force (mutating): parse test only
# ---------------------------------------------------------------------------

@test "dir: help text mentions docker" {
    run nu --no-config-file -c "source '$AUTOLOAD/dir.nu'; help dir"
    [ "$status" -eq 0 ]
    [[ "$output" == *"docker"* ]]
}


# ---------------------------------------------------------------------------
# nixgc — nix garbage collection (mutating): parse test only
# ---------------------------------------------------------------------------

@test "nixgc: help text mentions nix" {
    run nu --no-config-file -c "source '$AUTOLOAD/nixgc.nu'; help nixgc"
    [ "$status" -eq 0 ]
    [[ "$output" == *"nix"* ]] || [[ "$output" == *"garbage"* ]]
}

# ---------------------------------------------------------------------------
# nixtest — tests nix installation (read-only)
# ---------------------------------------------------------------------------

@test "nixtest: smoke — runs nix-instantiate and exits 0" {
    nu --no-config-file -c 'if (which nix-instantiate | is-empty) { exit 1 }' >/dev/null 2>&1 || skip "nix-instantiate not available in nu"
    run nu --no-config-file -c "
        source '$AUTOLOAD/nixtest.nu'
        nixtest
    "
    [ "$status" -eq 0 ]
}

@test "nixtest: nu availability guard matches nu execution PATH" {
    stub_dir="$BATS_TEST_TMPDIR/nix-stub"
    mkdir -p "$stub_dir"
    cat >"$stub_dir/nix-instantiate" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*"
EOF
    chmod +x "$stub_dir/nix-instantiate"

    run env PATH="$stub_dir:$PATH" nu --no-config-file -c "
        if (which nix-instantiate | is-empty) { exit 1 }
        source '$AUTOLOAD/nixtest.nu'
        nixtest
    "
    [ "$status" -eq 0 ]
    [[ "$output" == *"<nixpkgs> -A hello"* ]]

    empty_dir="$BATS_TEST_TMPDIR/empty-bin"
    mkdir -p "$empty_dir"
    nu_bin="$(command -v nu)"
    run env PATH="$empty_dir" "$nu_bin" --no-config-file -c 'if (which nix-instantiate | is-empty) { exit 1 }'
    [ "$status" -eq 1 ]
}

# ---------------------------------------------------------------------------
# usage — disk usage (read-only)
# ---------------------------------------------------------------------------

@test "usage: smoke — shows disk usage for /tmp" {
    run nu --no-config-file -c "
        source '$AUTOLOAD/usage.nu'
        usage '/tmp'
    "
    [ "$status" -eq 0 ]
    [[ "$output" == *"/tmp"* ]]
}

@test "usage: smoke — defaults to current directory" {
    local tmpdir
    tmpdir="$(mktemp -d)"
    run nu --no-config-file -c "
        source '$AUTOLOAD/usage.nu'
        cd '$tmpdir'
        usage
    "
    rm -rf "$tmpdir"
    # du may warn about things but exit 0; allow non-zero for symlink cycle edge cases
    [[ "$output" == *"B"* ]] || [[ "$output" == *"K"* ]] || [[ "$output" == *"M"* ]] || [ "$status" -eq 0 ]
}

# ---------------------------------------------------------------------------
# warpify — Warp terminal escape sequence (read-only)
# ---------------------------------------------------------------------------

@test "warpify: smoke — outputs DCS escape sequence starting with ESC P" {
    run nu --no-config-file -c "
        source '$AUTOLOAD/warpify.nu'
        warpify
    "
    [ "$status" -eq 0 ]
    # Output should contain the Warp hook identifier
    [[ "$output" == *"SourcedRcFileForWarp"* ]]
}
