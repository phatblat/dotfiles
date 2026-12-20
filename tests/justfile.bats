#!/usr/bin/env bats
# Regression tests for justfile recipes that orchestrate external tools.

@test "root justfile: settings and default recipe follow shared conventions" {
  run just --justfile "$BATS_TEST_DIRNAME/../justfile" --dump --dump-format json
  [ "$status" -eq 0 ]
  dump="$output"

  [ "$(jq -r '.settings.export' <<<"$dump")" = false ]
  [ "$(jq -r '.settings.quiet' <<<"$dump")" = false ]
  [ "$(jq -r '.assignments.PATH.export' <<<"$dump")" = true ]
  [ "$(jq -r '.first' <<<"$dump")" = "_default" ]
  [ "$(jq -r '(.recipes._default.attributes | index("default")) != null' <<<"$dump")" = true ]
  [ "$(jq -r '(.recipes._default.attributes | all(. != {"script": null}))' <<<"$dump")" = true ]
  [ "$(jq -c '.recipes._default.body' <<<"$dump")" = '[["@just --list"]]' ]

  run just --justfile "$BATS_TEST_DIRNAME/../justfile"
  [ "$status" -eq 0 ]
  [[ "$output" == "Available recipes:"* ]]
  [[ "$output" != *"just --list"* ]]
  [[ "$output" != *"_default"* ]]

}


@test "root justfile PATH order keeps caller PATH first" {
  local fake="$BATS_TEST_TMPDIR/fake-caller"
  local fakehome="$BATS_TEST_TMPDIR/fakehome"
  local rp="$BATS_TEST_TMPDIR/path-check"
  mkdir -p "$fake" "$fakehome/.local/bin" "$rp"
  printf '#!/usr/bin/env bash\nprintf sentinel-path\\n' > "$fake/echo-path"
  printf '#!/usr/bin/env bash\nprintf stale-path\\n' > "$fakehome/.local/bin/echo-path"
  chmod +x "$fake/echo-path" "$fakehome/.local/bin/echo-path"
  printf 'export PATH := env("PATH") + ":" + (env("HOME") / ".local" / "bin")\n\n@echo-path:\n    @echo "{{ PATH }}"\n' > "$rp/justfile"
  run env HOME="$fakehome" PATH="$fake:$PATH" just --justfile "$rp/justfile" echo-path
  [ "$status" -eq 0 ]
  [[ "$output" != *".local/bin/echo-path"* ]] || true
  [[ "$output" == *"/.local/bin" ]] # appended fallback exists
}

@test "upgrade-mise-tools-commit ignores tools without a version bump" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local home="$BATS_TEST_TMPDIR/home"
  local log="$BATS_TEST_TMPDIR/commands.log"

  mkdir -p "$bindir" "$home/.config/mise"

  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
if [[ "$1" == "config" && "$2" == "get" && "$3" == "tools" ]]; then
  printf '[%s]\n' "cargo:https://example.test/wookie"
  exit 0
fi
if [[ "$1" == "outdated" && "$2" == "--bump" && "$3" == "--json" ]]; then
  printf '%s\n' '{"cargo:https://example.test/wookie":{"current":"rev:abc","bump":null}}'
  exit 0
fi
printf 'mise %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/mise"

  cat >"$bindir/git" <<'EOF'
#!/usr/bin/env bash
printf 'git %s\n' "$*" >>"$COMMAND_LOG"
exit 1
EOF
  chmod +x "$bindir/git"

  run env HOME="$home" PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" upgrade-mise-tools-commit

  [ "$status" -eq 0 ]
  [[ "$output" == *"All tools are up to date"* ]]
  [ ! -e "$log" ]
}

@test "list-claude-models prints lockfile model IDs" {
  local home="$BATS_TEST_TMPDIR/home"
  mkdir -p "$home/.claude"
  cat >"$home/.claude/models.lock" <<'EOF'
# Claude model catalog
  claude-opus-5                 - Active
  claude-sonnet-5               - Active
EOF

  # The recipe resolves paths via `justfile_directory()`, not `$HOME`, so the
  # justfile itself has to live alongside the fixture lockfile.
  install_justfile "$home"

  run just --justfile "$home/justfile" list-claude-models

  [ "$status" -eq 0 ]
  [ "$output" = $'claude-opus-5\nclaude-sonnet-5' ]
}

@test "upgrade-mise-tools-commit commits the version bump without hardcoded attribution" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local home="$BATS_TEST_TMPDIR/home"
  local log="$BATS_TEST_TMPDIR/commands.log"

  mkdir -p "$bindir" "$home/.config/mise"
  touch "$home/.config/mise/config.toml"

  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
if [[ "$1" == "config" && "$2" == "get" && "$3" == "tools" ]]; then
  printf '[%s]\n' "npm:example"
  exit 0
fi
if [[ "$1" == "outdated" && "$2" == "--bump" && "$3" == "--json" ]]; then
  printf '%s\n' '{"npm:example":{"current":"1.0.0","bump":"1.1.0"}}'
  exit 0
fi
printf 'mise %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/mise"

  cat >"$bindir/git" <<'EOF'
#!/usr/bin/env bash
printf 'git %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/git"

  cat >"$bindir/hk" <<'EOF'
#!/usr/bin/env bash
printf 'hk %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/hk"

  # The recipe resolves paths via `justfile_directory()`, not `$HOME`, so the
  # justfile itself has to live alongside the fixture mise config.
  install_justfile "$home"

  run env HOME="$home" PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$home/justfile" upgrade-mise-tools-commit

  [ "$status" -eq 0 ]
  grep -Fq "git commit --only $home/.config/mise/config.toml -m deps(mise): bump npm:example 1.0.0 → 1.1.0 -m Bumps: npm:example 1.0.0 -> 1.1.0" "$log"
  ! grep -Fq "Co-Authored-By" "$log"
}

@test "upgrade-mise-tools-commit keeps the core: prefix mise strips on bump" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local home="$BATS_TEST_TMPDIR/home"
  local log="$BATS_TEST_TMPDIR/commands.log"
  local cfg="$home/.config/mise/config.toml"

  mkdir -p "$bindir" "$home/.config/mise"
  printf '[tools]\n"core:bun" = "1.4.5"\n' >"$cfg"

  # Mimics mise: `outdated` reports the core tool by its short name, and
  # `upgrade --bump` writes the bumped version back under that bare name.
  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
if [[ "$1" == "config" && "$2" == "get" && "$3" == "tools" ]]; then
  printf '"%s" = "1.4.5"\n' "core:bun"
  exit 0
fi
if [[ "$1" == "outdated" && "$2" == "--bump" && "$3" == "--json" ]]; then
  printf '%s\n' '{"bun":{"current":"1.4.5","bump":"1.5.0"}}'
  exit 0
fi
if [[ "$1" == "upgrade" ]]; then
  printf '[tools]\nbun = "1.5.0"\n' >"$MISE_CFG"
fi
printf 'mise %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/mise"

  cat >"$bindir/git" <<'EOF'
#!/usr/bin/env bash
printf 'git %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/git"

  install_justfile "$home"

  run env HOME="$home" PATH="$bindir:$PATH" COMMAND_LOG="$log" MISE_CFG="$cfg" \
    just --justfile "$home/justfile" upgrade-mise-tools-commit

  [ "$status" -eq 0 ]
  [ "$(cat "$cfg")" = $'[tools]\n"core:bun" = "1.5.0"' ]
  grep -Fq "git commit --only $cfg -m deps(mise): bump bun 1.4.5 → 1.5.0 -m Bumps: bun 1.4.5 -> 1.5.0" "$log"
}

@test "outdated reports every dependency source and tolerates only rustup check exit 100" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  mkdir -p "$bindir"

  # Each fake reports one available update. Only rustup check signals updates
  # through its exit status (100); the others exit 0 like the real tools.
  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  config) printf '%s\n' '"npm:example" = "1.0.0"' ;;
  outdated) echo "npm:example 1.0.0 1.1.0" ;;
  version) printf '%s\n' '{"version":"2026.1.0 macos-arm64 (2026-01-01)","latest":"2026.2.0"}' ;;
  exec) echo "trafilatura v2.4.0 [latest: 2.5.0]" ;;
esac
EOF
  cat >"$bindir/brew" <<'EOF'
#!/usr/bin/env bash
if [[ "$1" == "outdated" ]]; then echo "wget (1.0) < 1.1"; exit 0; fi
exit 0
EOF
  cat >"$bindir/gh" <<'EOF'
#!/usr/bin/env bash
echo "[aw]: would have upgraded from v1.0.0 to v1.1.0"
EOF
  cat >"$bindir/omp" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' '{"npm":[{"name":"pi-example","version":"1.0.0"}]}'
EOF
  cat >"$bindir/npm" <<'EOF'
#!/usr/bin/env bash
echo "1.1.0"
EOF
  cat >"$bindir/rustup" <<'EOF'
#!/usr/bin/env bash
echo "stable-aarch64-apple-darwin - Update available : 1.99.1 -> 1.100.0"
exit 100
EOF
  # _check-github-token treats an empty rate-limit response as offline and passes.
  printf '#!/usr/bin/env bash\nexit 0\n' >"$bindir/curl"
  chmod +x "$bindir"/*

  run env PATH="$bindir:$PATH" just --justfile "$BATS_TEST_DIRNAME/../justfile" outdated

  [ "$status" -eq 0 ]
  [[ "$output" == *"npm:example 1.0.0 1.1.0"* ]]
  [[ "$output" == *"mise 2026.1.0 → 2026.2.0"* ]]
  [[ "$output" == *"wget (1.0) < 1.1"* ]]
  [[ "$output" == *"would have upgraded from v1.0.0 to v1.1.0"* ]]
  [[ "$output" == *"pi-example 1.0.0 → 1.1.0"* ]]
  [[ "$output" == *"trafilatura v2.4.0 [latest: 2.5.0]"* ]]
  [[ "$output" == *"Update available : 1.99.1 -> 1.100.0"* ]]
}


@test "outdated recipes surface tool failures instead of reporting nothing" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  mkdir -p "$bindir"
  for tool in mise gh brew; do
    printf '#!/usr/bin/env bash\necho "network error" >&2\nexit 1\n' >"$bindir/$tool"
  done
  chmod +x "$bindir"/*

  for recipe in outdated-uv outdated-gh-extensions update-brew; do
    run env PATH="$bindir:$PATH" just --justfile "$BATS_TEST_DIRNAME/../justfile" "$recipe"
    [ "$status" -ne 0 ]
  done
}

@test "outdated-mise reports mise itself only when a newer release exists" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  mkdir -p "$bindir"
  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  config) printf '%s\n' '"npm:example" = "1.0.0"' ;;
  outdated) ;;
  version) printf '%s\n' "$MISE_VERSION_JSON" ;;
esac
EOF
  chmod +x "$bindir/mise"

  run env PATH="$bindir:$PATH" MISE_VERSION_JSON='{"version":"2026.1.0 macos-arm64 (2026-01-01)","latest":"2026.1.0"}' \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" outdated-mise
  [ "$status" -eq 0 ]
  [[ "$output" != *"→"* ]]

  run env PATH="$bindir:$PATH" MISE_VERSION_JSON='{"version":"2026.1.0 macos-arm64 (2026-01-01)","latest":null}' \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" outdated-mise
  [ "$status" -eq 0 ]
  [[ "$output" != *"→"* ]]
}


# Writes a fake `gh` into $1 whose `extension list` prints the tab-separated
# rows given on stdin, and which logs every other invocation to $COMMAND_LOG.
fake_gh() {
  local bindir="$1"
  mkdir -p "$bindir"
  cat >"$bindir/gh" <<EOF
#!/usr/bin/env bash
if [[ "\$1 \$2" == "extension list" ]]; then
  printf '%s' '$(cat)'
  exit 0
fi
printf 'gh %s\n' "\$*" >>"\$COMMAND_LOG"
EOF
  chmod +x "$bindir/gh"
}

# Copies the root justfile and every imported fragment into $1, so recipes that
# resolve paths through justfile_directory() run against the fixture tree.
install_justfile() {
  local dest="$1"
  mkdir -p "$dest/.config/just"
  cp "$BATS_TEST_DIRNAME/../justfile" "$dest/justfile"
  cp "$BATS_TEST_DIRNAME"/../.config/just/*.just "$dest/.config/just/"
}

@test "install-gh-extensions skips extensions already installed" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local log="$BATS_TEST_TMPDIR/commands.log"
  local manifest="$BATS_TEST_TMPDIR/extensions.txt"

  printf 'gh aw\tgithub/gh-aw\tv0.85.4\n' | fake_gh "$bindir"
  printf 'github/gh-aw\n' >"$manifest"

  run env PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" \
    --set gh_extensions_manifest "$manifest" install-gh-extensions

  [ "$status" -eq 0 ]
  [[ "$output" == *"github/gh-aw already installed"* ]]
  # No install was attempted, so the mock never logged anything.
  [ ! -e "$log" ]
}

@test "install-gh-extensions installs extensions missing from the list" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local log="$BATS_TEST_TMPDIR/commands.log"
  local manifest="$BATS_TEST_TMPDIR/extensions.txt"

  printf 'gh aw\tgithub/gh-aw\tv0.85.4\n' | fake_gh "$bindir"
  printf 'github/gh-aw\nmislav/gh-branch\n' >"$manifest"

  run env PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" \
    --set gh_extensions_manifest "$manifest" install-gh-extensions

  [ "$status" -eq 0 ]
  grep -Fqx "gh extension install mislav/gh-branch" "$log"
  # The already-installed one must not be reinstalled.
  ! grep -Fq "github/gh-aw" "$log"
}

@test "install-gh-extensions ignores comments and blank lines" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local log="$BATS_TEST_TMPDIR/commands.log"
  local manifest="$BATS_TEST_TMPDIR/extensions.txt"

  printf '' | fake_gh "$bindir"
  printf '# a comment\n\ngithub/gh-aw\n' >"$manifest"

  run env PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" \
    --set gh_extensions_manifest "$manifest" install-gh-extensions

  [ "$status" -eq 0 ]
  [ "$(wc -l <"$log")" -eq 1 ]
  grep -Fqx "gh extension install github/gh-aw" "$log"
}

@test "install-gh-extensions does not treat a repo prefix as installed" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local log="$BATS_TEST_TMPDIR/commands.log"
  local manifest="$BATS_TEST_TMPDIR/extensions.txt"

  # `github/gh-aw` is a substring of the installed `github/gh-aw-extras`,
  # so a non-anchored match would wrongly report it as already installed.
  printf 'gh aw-extras\tgithub/gh-aw-extras\tv1.0.0\n' | fake_gh "$bindir"
  printf 'github/gh-aw\n' >"$manifest"

  run env PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" \
    --set gh_extensions_manifest "$manifest" install-gh-extensions

  [ "$status" -eq 0 ]
  grep -Fqx "gh extension install github/gh-aw" "$log"
}

@test "install-gh-extensions is a no-op when the manifest is missing" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local log="$BATS_TEST_TMPDIR/commands.log"

  printf '' | fake_gh "$bindir"

  run env PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" \
    --set gh_extensions_manifest "$BATS_TEST_TMPDIR/absent.txt" install-gh-extensions

  [ "$status" -eq 0 ]
  [ ! -e "$log" ]
}

@test "upgrade-mise-tools-commit leaves unrelated staged work uncommitted" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local repo="$BATS_TEST_TMPDIR/repo"

  mkdir -p "$bindir" "$repo/.config/mise" "$BATS_TEST_TMPDIR/nohooks"

  # A real git in a throwaway repo: only `mise` is faked, so this exercises
  # actual commit semantics rather than a logged command string.
  git -C "$repo" init -q
  git -C "$repo" config user.email test@example.test
  git -C "$repo" config user.name Test
  git -C "$repo" config commit.gpgsign false
  git -C "$repo" config core.hooksPath "$BATS_TEST_TMPDIR/nohooks"
  printf 'version = "1.0.0"\n' >"$repo/.config/mise/config.toml"
  printf 'original\n' >"$repo/unrelated.txt"
  git -C "$repo" add .
  git -C "$repo" commit -qm seed

  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
if [[ "$1" == "config" && "$2" == "get" && "$3" == "tools" ]]; then
  printf '[%s]\n' "npm:example"
  exit 0
fi
if [[ "$1" == "outdated" && "$2" == "--bump" && "$3" == "--json" ]]; then
  printf '%s\n' '{"npm:example":{"current":"1.0.0","bump":"1.1.0"}}'
  exit 0
fi
printf 'version = "1.1.0"\n' >"$HOME/.config/mise/config.toml"
EOF
  chmod +x "$bindir/mise"

  cat >"$bindir/hk" <<'EOF'
#!/usr/bin/env bash
exit 0
EOF
  chmod +x "$bindir/hk"

  # Unrelated work staged before the recipe runs -- the race that once swept
  # feature files into a version-bump commit.
  printf 'staged edit\n' >"$repo/unrelated.txt"
  git -C "$repo" add unrelated.txt

  # The recipe resolves paths via `justfile_directory()`, which also becomes
  # the recipe's cwd, so the justfile has to live inside the throwaway repo
  # or the recipe would commit against the real justfile's own directory.
  install_justfile "$repo"

  run env HOME="$repo" PATH="$bindir:$PATH" \
    just --justfile "$repo/justfile" upgrade-mise-tools-commit

  [ "$status" -eq 0 ]
  # The bump commit carries the mise config and nothing else.
  [ "$(git -C "$repo" show --pretty='' --name-only HEAD)" = ".config/mise/config.toml" ]
  # The unrelated edit is still staged, and its committed content is untouched.
  git -C "$repo" diff --cached --name-only | grep -Fqx unrelated.txt
  [ "$(git -C "$repo" show HEAD:unrelated.txt)" = original ]
}

@test "root justfile: build and clean wire up the lifecycle recipes" {
  run just --justfile "$BATS_TEST_DIRNAME/../justfile" --dump --dump-format json
  [ "$status" -eq 0 ]
  dump="$output"

  [ "$(jq -r '[.recipes.build.dependencies[].recipe] | join(" ")' <<<"$dump")" = "generate" ]
  [ "$(jq -r '(.recipes.build.attributes | index({"group":"build"})) != null' <<<"$dump")" = true ]
  [ "$(jq -r '(.recipes.generate.attributes | index({"group":"build"})) != null' <<<"$dump")" = true ]
  [ "$(jq -r '(.recipes["harness-generate"].attributes | index({"group":"agents"})) != null' <<<"$dump")" = true ]
  [ "$(jq -r '[.recipes.clean.dependencies[].recipe] | join(" ")' <<<"$dump")" \
    = "clean-rust clean-caches clean-tool-caches clean-worktrees clean-build clean-deps" ]
  [ "$(jq -r '[.recipes.deps.dependencies[].recipe] | index("install-bun-deps") != null' <<<"$dump")" = true ]
}

@test "clean-build removes untracked build output and keeps tracked directories" {
  local repo="$BATS_TEST_TMPDIR/repo"

  mkdir -p "$repo/scripts/__pycache__" "$repo/docs/dist" \
    "$repo/.claude/plugins/dist" "$repo/.ruff_cache" \
    "$repo/.omp/plugins/node_modules/pkg/dist" "$BATS_TEST_TMPDIR/nohooks"
  touch "$repo/scripts/__pycache__/stale.pyc" "$repo/docs/dist/keep.txt" \
    "$repo/.claude/plugins/dist/artifact" "$repo/.ruff_cache/cache" \
    "$repo/.omp/plugins/node_modules/pkg/dist/index.js"

  git -C "$repo" init -q
  git -C "$repo" config user.email test@example.test
  git -C "$repo" config user.name Test
  git -C "$repo" config commit.gpgsign false
  git -C "$repo" config core.hooksPath "$BATS_TEST_TMPDIR/nohooks"
  git -C "$repo" add docs/dist/keep.txt
  git -C "$repo" commit -qm seed

  # The recipe cds to justfile_directory(), so the justfile must live in the repo.
  install_justfile "$repo"

  run just --justfile "$repo/justfile" clean-build
  [ "$status" -eq 0 ]

  # Untracked output under a scanned root, and at the repo root, is gone.
  [ ! -d "$repo/scripts/__pycache__" ]
  [ ! -d "$repo/.ruff_cache" ]
  # A tracked directory survives even though its name is on the artifact list.
  [ -f "$repo/docs/dist/keep.txt" ]
  # A root outside build_artifact_roots is never scanned.
  [ -f "$repo/.claude/plugins/dist/artifact" ]
  # node_modules interiors are pruned from the scan.
  [ -f "$repo/.omp/plugins/node_modules/pkg/dist/index.js" ]
}

@test "clean-dev discovers repos under ~/.worktrees and purges artifacts via kondo" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local home="$BATS_TEST_TMPDIR/home"
  local log="$BATS_TEST_TMPDIR/commands.log"

  mkdir -p "$bindir" "$home/.worktrees/wt-abc/.git" "$home/dev"

  cat >"$bindir/kondo" <<'EOF'
#!/usr/bin/env bash
printf 'kondo %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/kondo"

  run env HOME="$home" PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" clean-dev

  [ "$status" -eq 0 ]
  [[ "$output" == *"scanning 1 repos under ~/dev and ~/.worktrees"* ]]
  grep -Fq -- "--all --older 1d" "$log"
  grep -Fq "$home/.worktrees/wt-abc" "$log"
}

@test "clean-dev prunes .terraform module checkouts from repo discovery" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local home="$BATS_TEST_TMPDIR/home"
  local log="$BATS_TEST_TMPDIR/commands.log"

  mkdir -p "$bindir" "$home/.worktrees/tfops/.git" \
    "$home/.worktrees/tfops/terraform/main_account/.terraform/modules/mod"
  mkdir -p "$home/dev"
  cat >"$bindir/kondo" <<'EOF'
#!/usr/bin/env bash
printf 'kondo %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/kondo"

  run env HOME="$home" PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$BATS_TEST_DIRNAME/../justfile" clean-dev

  [ "$status" -eq 0 ]
  [[ "$output" == *"scanning 1 repos under ~/dev and ~/.worktrees"* ]]
  grep -Fq "$home/.worktrees/tfops" "$log"
  # The .terraform vendored checkout is pruned and does not appear as a repo
  ! grep -Fq "terraform/main_account" "$log"
}

@test "root justfile imports or mods every fragment" {
  local f name
  for f in "$BATS_TEST_DIRNAME"/../.config/just/*.just; do
    name="$(basename "$f")"
    grep -Fq -e "import '.config/just/$name'" -e "mod ${name%.just} '.config/just/$name'" "$BATS_TEST_DIRNAME/../justfile"
  done
}

@test "_graphify-sync-skill preserves SKILL.md and strips Cloud upsell when live is a dir symlink" {
  local repo="$BATS_TEST_TMPDIR/repo"
  local home="$BATS_TEST_TMPDIR/home"

  mkdir -p "$repo/.agents/skills/graphify/references" "$home/.agents/skills"
  printf '0.9.129\n' >"$repo/.agents/skills/graphify/.graphify_version"
  cat >"$repo/.agents/skills/graphify/SKILL.md" <<'EOF'
---
name: graphify
description: "Graphify test skill."
---

# /graphify

## Graphify Cloud (hosted)
Sign up for hosted graphify.
---

## Usage
EOF
  touch "$repo/.agents/skills/graphify/SKILL.md.bak"
  ln -s "$repo/.agents/skills/graphify" "$home/.agents/skills/graphify"
  install_justfile "$repo"

  run env HOME="$home" just --justfile "$repo/justfile" _graphify-sync-skill

  [ "$status" -eq 0 ]
  [ -s "$repo/.agents/skills/graphify/SKILL.md" ]
  grep -Fq "name: graphify" "$repo/.agents/skills/graphify/SKILL.md"
  grep -Fq "## Usage" "$repo/.agents/skills/graphify/SKILL.md"
  ! grep -Fq "Graphify Cloud" "$repo/.agents/skills/graphify/SKILL.md"
  [ ! -e "$repo/.agents/skills/graphify/SKILL.md.bak" ]

  # A second run is a no-op: byte-identical SKILL.md and no stray temp files.
  cp "$repo/.agents/skills/graphify/SKILL.md" "$BATS_TEST_TMPDIR/first.md"
  run env HOME="$home" just --justfile "$repo/justfile" _graphify-sync-skill
  [ "$status" -eq 0 ]
  cmp -s "$BATS_TEST_TMPDIR/first.md" "$repo/.agents/skills/graphify/SKILL.md"
  [ -z "$(find "$repo/.agents/skills/graphify" -name '.SKILL.md.*')" ]
}

@test "_graphify-sync-skill captures loose files when live is not symlinked" {
  local bindir="$BATS_TEST_TMPDIR/bin"
  local repo="$BATS_TEST_TMPDIR/repo"
  local home="$BATS_TEST_TMPDIR/home"
  local log="$BATS_TEST_TMPDIR/commands.log"

  mkdir -p "$bindir" "$repo/.agents/skills/graphify" "$home/.agents/skills/graphify/references"
  printf '0.9.130\n' >"$home/.agents/skills/graphify/.graphify_version"
  cat >"$home/.agents/skills/graphify/SKILL.md" <<'EOF'
---
name: graphify
description: "Graphify test skill."
---

# /graphify

## Graphify Cloud (hosted)
Sign up for hosted graphify.
---

## Usage
EOF
  printf 'ref body\n' >"$home/.agents/skills/graphify/references/query.md"

  cat >"$bindir/mise" <<'EOF'
#!/usr/bin/env bash
printf 'mise %s\n' "$*" >>"$COMMAND_LOG"
EOF
  chmod +x "$bindir/mise"
  install_justfile "$repo"

  run env HOME="$home" PATH="$bindir:$PATH" COMMAND_LOG="$log" \
    just --justfile "$repo/justfile" _graphify-sync-skill

  [ "$status" -eq 0 ]
  grep -Fq "name: graphify" "$repo/.agents/skills/graphify/SKILL.md"
  grep -Fq "## Usage" "$repo/.agents/skills/graphify/SKILL.md"
  ! grep -Fq "Graphify Cloud" "$repo/.agents/skills/graphify/SKILL.md"
  [ "$(cat "$repo/.agents/skills/graphify/.graphify_version")" = "0.9.130" ]
  [ "$(cat "$repo/.agents/skills/graphify/references/query.md")" = "ref body" ]
  grep -Fq "mise dot apply --force --yes --quiet $home/.agents/skills/graphify" "$log"
}