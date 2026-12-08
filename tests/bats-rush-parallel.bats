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

@test "bats-rush-parallel handles --halt=..., disable values, empty args, and missing values" {
    stub_dir="$BATS_TEST_TMPDIR/bin"
    mkdir -p "$stub_dir"
    cat >"$stub_dir/rush" <<'EOF'
#!/usr/bin/env bash
if [[ $# -eq 0 ]]; then
    echo "NO_ARGS"
else
    printf '%s\n' "$@"
fi
EOF
    chmod +x "$stub_dir/rush"

    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt=now,fail=1 -- echo ok
    [ "$status" -eq 0 ]
    expected=$'--stop-on-error\n--\necho\nok'
    [ "$output" = "$expected" ]

    # GNU parallel's never/0 disable halting rather than enabling fail-fast.
    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt never --halt=0 -- echo ok
    [ "$status" -eq 0 ]
    expected=$'--\necho\nok'
    [ "$output" = "$expected" ]

    # Zero arguments must not trip Bash 3.2 set -u on empty array expansion.
    run env PATH="$stub_dir:$PATH" /bin/bash "$WRAPPER"
    [ "$status" -eq 0 ]
    [ "$output" = "NO_ARGS" ]

    # Missing or empty values (including `--halt -- ...`) exit 2.
    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt
    [ "$status" -eq 2 ]

    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt=
    [ "$status" -eq 2 ]

    run env PATH="$stub_dir:$PATH" "$WRAPPER" --halt -- echo --halt untouched
    [ "$status" -eq 2 ]
}

@test "bats --abort --jobs 2 with bats-rush-parallel stops early on first failure" {
    command_exists rush || skip "rush not installed"

    suite_dir="$BATS_TEST_TMPDIR/suite"
    marker="$BATS_TEST_TMPDIR/later-ran"
    mkdir -p "$suite_dir"

    cat >"$suite_dir/01-fail.bats" <<'EOF'
@test "fails immediately" {
    false
}
EOF
    # Occupy the second worker slot while 01-fail.bats exits non-zero so
    # 03-later.bats cannot be scheduled before rush observes the failure.
    cat >"$suite_dir/02-hold-slot.bats" <<'EOF'
@test "holds second slot" {
    sleep 1
}
EOF
    cat >"$suite_dir/03-later.bats" <<EOF
@test "queued test should not run after abort" {
    touch "$marker"
}
EOF

    run bats --abort --jobs 2 --no-parallelize-within-files --parallel-binary-name "$WRAPPER" "$suite_dir"
    [ "$status" -ne 0 ]
    [[ "$output" == *"not ok 1 fails immediately"* ]]
    [[ "$output" != *"unknown flag: --halt"* ]]
    [ ! -e "$marker" ]
}
