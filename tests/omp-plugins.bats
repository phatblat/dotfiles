#!/usr/bin/env bats

load helpers/setup

setup() {
    REPO_ROOT="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
    WORK="$BATS_TEST_TMPDIR/work"
    FAKE_HOME="$WORK/home"
    FAKE_REPO="$WORK/repo"
    STUB_BIN="$WORK/bin"
    LOG="$WORK/calls.log"
    mkdir -p "$FAKE_HOME/.omp/plugins" "$FAKE_REPO/.omp/plugins" "$FAKE_REPO/.config" "$FAKE_REPO/scripts" "$STUB_BIN"

    cp "$REPO_ROOT/justfile" "$FAKE_REPO/justfile"
    cp -R "$REPO_ROOT/.config/just" "$FAKE_REPO/.config/just"
    cp "$REPO_ROOT/scripts/format-json.py" "$FAKE_REPO/scripts/format-json.py"

    cat >"$FAKE_REPO/.omp/plugins/package.json" <<'EOF'
{
  "dependencies": {
    "pi-continual-harness": "^0.25.0"
  },
  "name": "omp-plugins",
  "private": true
}
EOF
    ln -s "$FAKE_REPO/.omp/plugins/package.json" "$FAKE_HOME/.omp/plugins/package.json"
    cat >"$FAKE_REPO/.omp/plugins/omp-plugins.lock.json" <<'EOF'
{
  "plugins": {
    "pi-continual-harness": {
      "enabled": true,
      "enabledFeatures": null,
      "version": "0.18.0"
    }
  },
  "settings": {}
}
EOF

    cat >"$STUB_BIN/bun" <<EOF
#!/usr/bin/env bash
printf 'bun cwd=%s args=%s\n' "\$PWD" "\$*" >>"$LOG"
mkdir -p "\$PWD/node_modules/pi-continual-harness"
EOF
    chmod +x "$STUB_BIN/bun"

    cat >"$STUB_BIN/omp" <<EOF
#!/usr/bin/env bash
printf 'omp cwd=%s args=%s\n' "\$PWD" "\$*" >>"$LOG"
if [[ "\$1 \$2" == "plugin install" || "\$1 \$2" == "plugin doctor" ]]; then
    printf '{"settings":{},"plugins":{"pi-continual-harness":{"version":"0.25.0","enabled":true,"enabledFeatures":null}}}' >"\$HOME/.omp/plugins/omp-plugins.lock.json"
fi
EOF
    chmod +x "$STUB_BIN/omp"
}

@test "omp-plugins-update runs in \$HOME/.omp/plugins and syncs formatted lockfile to both live and checkout" {
    run env HOME="$FAKE_HOME" PATH="$STUB_BIN:$PATH" just --justfile "$FAKE_REPO/justfile" omp-plugins-update
    [ "$status" -eq 0 ]

    log_content="$(cat "$LOG")"
    [[ "$log_content" == *"bun cwd=$FAKE_HOME/.omp/plugins args=update"* ]]
    [[ "$log_content" == *"omp cwd=$FAKE_HOME/.omp/plugins args=plugin install pi-continual-harness@^0.25.0 --force"* ]]
    [[ "$log_content" == *"omp cwd=$FAKE_HOME/.omp/plugins args=plugin doctor --fix"* ]]
    [ ! -d "$FAKE_REPO/.omp/plugins/node_modules" ]
    [ -d "$FAKE_HOME/.omp/plugins/node_modules/pi-continual-harness" ]

    run python3 "$FAKE_REPO/scripts/format-json.py" --check "$FAKE_REPO/.omp/plugins/omp-plugins.lock.json"
    [ "$status" -eq 0 ]
    cmp -s "$FAKE_HOME/.omp/plugins/omp-plugins.lock.json" "$FAKE_REPO/.omp/plugins/omp-plugins.lock.json"
    grep -q '"version": "0.25.0"' "$FAKE_REPO/.omp/plugins/omp-plugins.lock.json"
}

@test "omp-plugins-update handles missing dependencies key without error" {
    cat >"$FAKE_REPO/.omp/plugins/package.json" <<'EOF'
{
  "name": "omp-plugins",
  "private": true
}
EOF
    run env HOME="$FAKE_HOME" PATH="$STUB_BIN:$PATH" just --justfile "$FAKE_REPO/justfile" omp-plugins-update
    [ "$status" -eq 0 ]
}

@test "omp-plugins-reinstall discards and reinstalls \$HOME/.omp/plugins/node_modules and syncs lockfile" {
    mkdir -p "$FAKE_HOME/.omp/plugins/node_modules/stale-pkg"
    run env HOME="$FAKE_HOME" PATH="$STUB_BIN:$PATH" just --justfile "$FAKE_REPO/justfile" omp-plugins-reinstall
    [ "$status" -eq 0 ]

    [ ! -d "$FAKE_HOME/.omp/plugins/node_modules/stale-pkg" ]
    [ -d "$FAKE_HOME/.omp/plugins/node_modules/pi-continual-harness" ]
    [ ! -d "$FAKE_REPO/.omp/plugins/node_modules" ]
    cmp -s "$FAKE_HOME/.omp/plugins/omp-plugins.lock.json" "$FAKE_REPO/.omp/plugins/omp-plugins.lock.json"
    grep -q '"version": "0.25.0"' "$FAKE_REPO/.omp/plugins/omp-plugins.lock.json"
}

@test "install-bun-deps installs in \$HOME/.omp/plugins rather than checkout" {
    run env HOME="$FAKE_HOME" PATH="$STUB_BIN:$PATH" just --justfile "$FAKE_REPO/justfile" install-bun-deps
    [ "$status" -eq 0 ]

    log_content="$(cat "$LOG")"
    [[ "$log_content" == *"bun cwd=$FAKE_HOME/.omp/plugins args=install"* ]]
    [ -d "$FAKE_HOME/.omp/plugins/node_modules/pi-continual-harness" ]
    [ ! -d "$FAKE_REPO/.omp/plugins/node_modules" ]
}

@test "clean-deps removes both deployed \$HOME and legacy checkout node_modules" {
    mkdir -p "$FAKE_HOME/.omp/plugins/node_modules/deployed"
    mkdir -p "$FAKE_REPO/.omp/plugins/node_modules/legacy"
    run env HOME="$FAKE_HOME" PATH="$STUB_BIN:$PATH" just --justfile "$FAKE_REPO/justfile" clean-deps
    [ "$status" -eq 0 ]

    [ ! -d "$FAKE_HOME/.omp/plugins/node_modules" ]
    [ ! -d "$FAKE_REPO/.omp/plugins/node_modules" ]
}
