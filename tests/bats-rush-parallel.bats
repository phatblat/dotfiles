#!/usr/bin/env bats

load helpers/setup

setup() {
    REPO_ROOT="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
    WRAPPER="$REPO_ROOT/scripts/bats-rush-parallel"
}

@test "bats-rush-parallel translates --halt before -- into --stop-on-error" {
    stub_dir="$BATS_TEST_TMPDIR/bin"
    mkdir -p "$stub_dir"
    cat >"$stub_dir/rush" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$@"
EOF
    chmod +x "$stub_dir/rush"

    run env PATH="$stub_dir:$PATH" "$WRAPPER" --keep-order --jobs 4 --halt now,fail=1 -- bats-exec-file --halt untouched
    [ "$status" -eq 0 ]
    expected=$'--keep-order\n--jobs\n4\n--stop-on-error\n--\nbats-exec-file\n--halt\nuntouched'
    [ "$output" = "$expected" ]
}

@test "bats-rush-parallel translates --halt=... form and errors on missing value" {
    stub_dir="$BATS_TEST_TMPDIR/bin"
    mkdir -p "$stub_dir"
    cat >"$stub_dir/rush" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$@"
EOF
    chmod +x "$stub_dir/rush"

    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt=now,fail=1 -- echo ok
    [ "$status" -eq 0 ]
    expected=$'--stop-on-error\n--\necho\nok'
    [ "$output" = "$expected" ]

    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt
    [ "$status" -eq 2 ]
}

@test "bats --abort --jobs 2 with bats-rush-parallel stops early on first failure" {
    command_exists rush || skip "rush not installed"

    suite_dir="$BATS_TEST_TMPDIR/suite"
    marker="$BATS_TEST_TMPDIR/slow-ran"
    mkdir -p "$suite_dir"

    cat >"$suite_dir/01-fail.bats" <<'EOF'
@test "fails immediately" {
    false
}
EOF
    cat >"$suite_dir/02-pass.bats" <<'EOF'
@test "passes quickly" {
    true
}
EOF
    cat >"$suite_dir/03-slow.bats" <<EOF
@test "slow test should not finish after abort" {
    sleep 5
    touch "$marker"
}
EOF

    run bats --abort --jobs 2 --no-parallelize-within-files --parallel-binary-name "$WRAPPER" "$suite_dir"
    [ "$status" -ne 0 ]
    [[ "$output" != *"unknown flag: --halt"* ]]
    [ ! -e "$marker" ]
}
