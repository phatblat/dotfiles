# Rust binary for several targets

A tool whose release is one archive per target plus a checksum file. Replace `<name>` with the binary name. Asset names are `<name>-<version>-<target>.tar.gz` and `SHA256SUMS`; keep them when converting an existing repository.

## Recipes

Append to the `justfile`. The file's header must already set `set script-interpreter := ['bash', '-eu']` and `set unstable`, as the `justfile` skill's header does.

```just
#
# release group recipes
#

# Print the version in Cargo.toml
[group('release')]
release-version:
    @sed -n 's/^version = "\(.*\)"$/\1/p' Cargo.toml | head -n 1

# Print the manifest version when origin has no tag for it, and nothing when it is already released
[group('release')]
[script]
release-pending:
    set -o pipefail
    version="$(just release-version)"
    rc=0
    git ls-remote --exit-code --tags origin "refs/tags/v${version}" >/dev/null || rc=$?
    case "$rc" in
        0) ;;
        2) echo "$version" ;;
        *) echo "release-pending: cannot read tags from origin" >&2; exit 1 ;;
    esac

# Set the version, cut the changelog, and commit `release: v<version>` on the current branch
[group('release')]
[script]
release-prepare version:
    set -o pipefail
    version='{{ version }}'
    fail() { echo "release-prepare: $*" >&2; exit 1; }
    [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "version must be X.Y.Z without a leading v, got '$version'"
    [[ "$(git branch --show-current)" != main ]] || fail "run on a release branch, not main"
    [[ -z "$(git status --porcelain)" ]] || fail "working tree is not clean"
    grep -qx '## \[Unreleased\]' CHANGELOG.md || fail "CHANGELOG.md has no [Unreleased] section"
    if grep -qF "## [${version}]" CHANGELOG.md; then fail "CHANGELOG.md already has a section for $version"; fi
    rc=0
    git ls-remote --exit-code --tags origin "refs/tags/v${version}" >/dev/null || rc=$?
    [[ "$rc" == 2 ]] || fail "tag v${version} already exists on origin, or origin is unreachable"
    previous="$(git describe --tags --abbrev=0 --match 'v[0-9]*' 2>/dev/null || true)"
    url="$(git remote get-url origin | sed -e 's#^git@github.com:#https://github.com/#' -e 's#\.git$##')"
    if [[ -n "$previous" ]]; then link="${url}/compare/${previous}...v${version}"; else link="${url}/releases/tag/v${version}"; fi
    awk -v v="$version" '!done && /^version = "/ { print "version = \"" v "\""; done = 1; next } { print }' Cargo.toml > Cargo.toml.tmp
    mv Cargo.toml.tmp Cargo.toml
    cargo update --workspace --quiet
    awk -v v="$version" -v d="$(date -u +%Y-%m-%d)" -v url="$url" -v link="$link" '
        function refs() { print "[Unreleased]: " url "/compare/v" v "...HEAD"; print "[" v "]: " link; seen = 1 }
        $0 == "## [Unreleased]" { print; print ""; print "## [" v "] - " d; next }
        index($0, "[Unreleased]: ") == 1 { refs(); next }
        { print; last = $0 }
        END { if (!seen) { if (last != "") print ""; refs() } }
    ' CHANGELOG.md > CHANGELOG.md.tmp
    mv CHANGELOG.md.tmp CHANGELOG.md
    just check
    git add Cargo.toml Cargo.lock CHANGELOG.md
    git commit --quiet -m "release: v${version}" -- Cargo.toml Cargo.lock CHANGELOG.md
    echo "release-prepare: committed release: v${version}; open a pull request"

# Build the release binary for <target> and package it into dist/
[group('release')]
[script]
release-build target:
    set -o pipefail
    name="<name>-$(just release-version)-{{ target }}"
    cargo build --release --locked --target '{{ target }}'
    mkdir -p dist
    COPYFILE_DISABLE=1 tar -czf "dist/${name}.tar.gz" -C 'target/{{ target }}/release' <name> -C "$PWD" LICENSE.md

# Publish the manifest version as a GitHub release when it has no tag; do nothing otherwise
[group('release')]
[script]
release:
    set -o pipefail
    version="$(just release-pending)"
    if [[ -z "$version" ]]; then echo "release: v$(just release-version) is already released"; exit 0; fi
    grep -qF "## [${version}]" CHANGELOG.md || { echo "release: CHANGELOG.md has no section for $version" >&2; exit 1; }
    compgen -G 'dist/*.tar.gz' >/dev/null || just release-build "$(rustc -vV | sed -n 's/^host: //p')"
    (cd dist && shasum -a 256 *.tar.gz > SHA256SUMS)
    notes="$(mktemp)"
    awk -v h="## [${version}]" 'index($0, h) == 1 { p = 1; next } /^## \[/ || /^\[[^]]*\]: / { p = 0 } p' CHANGELOG.md > "$notes"
    gh release create "v${version}" --target "$(git rev-parse HEAD)" --title "v${version}" --notes-file "$notes" dist/*
```

Notes on the bodies:

- `release-version` reads the first `version = "..."` line, which is the `[package]` version when `[package]` is the first table. A workspace that keeps the version under `[workspace.package]` needs both this recipe and the `awk` in `release-prepare` pointed at that table.
- `release-prepare` leaves the tree modified when `just check` fails after the version edit. Fix the failure and re-run after `git restore Cargo.toml Cargo.lock CHANGELOG.md`.
- The first release of a manifest that already holds the target version changes only `CHANGELOG.md`; that is expected.
- `COPYFILE_DISABLE=1` keeps macOS `tar` from adding `._*` entries to the archive. It is ignored elsewhere.
- `release` builds for the host only when `dist/` is empty, so a local run still works. In CI the `build` job fills `dist/` first.
- `gh release create --target` creates the tag at that commit. The tag is lightweight.
- **Partial publish:** with assets attached, `gh release create` creates a draft, uploads every asset, then publishes, and deletes the draft when an upload or the publish fails. GitHub creates the tag only when the draft is published, so a failed run leaves no tag and a `workflow_dispatch` re-run publishes the same version. If gh reports `cleaning up draft failed`, delete the leftover draft (`gh release delete v<version> --yes`) before re-running.

Add `/dist` to `.gitignore` and `rm -rf dist` to `clean`.

## Workflow

`.github/workflows/release.yml`. Resolve each action's current release to a commit SHA when writing the file, and write the version as a trailing comment.

```yaml
name: Release

on:
  push:
    branches: [main]
    paths: [Cargo.toml, CHANGELOG.md]
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: release
  cancel-in-progress: false

jobs:
  pending:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    outputs:
      version: ${{ steps.pending.outputs.version }}
    steps:
      - uses: actions/checkout@<sha> # <version>
      - uses: jdx/mise-action@<sha> # <version>
      - id: pending
        run: |
          version="$(just release-pending)"
          echo "version=${version}" >> "$GITHUB_OUTPUT"

  build:
    needs: pending
    if: needs.pending.outputs.version != ''
    strategy:
      matrix:
        include:
          - target: aarch64-apple-darwin
            runner: macos-15
          - target: x86_64-unknown-linux-gnu
            runner: ubuntu-24.04
          - target: aarch64-unknown-linux-gnu
            runner: ubuntu-24.04-arm
    runs-on: ${{ matrix.runner }}
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@<sha> # <version>
      - uses: jdx/mise-action@<sha> # <version>
      - run: just release-build ${{ matrix.target }}
      - uses: actions/upload-artifact@<sha> # <version>
        with:
          name: dist-${{ matrix.target }}
          path: dist/*.tar.gz
          if-no-files-found: error

  release:
    needs: build
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions:
      contents: write
    steps:
      - uses: actions/checkout@<sha> # <version>
      - uses: jdx/mise-action@<sha> # <version>
      - uses: actions/download-artifact@<sha> # <version>
        with:
          path: dist
          merge-multiple: true
      - run: just release
        env:
          GH_TOKEN: ${{ github.token }}
```

Notes on the workflow:

- The `paths` filter only saves runner time. A push that touches those files without changing the version runs `pending`, finds nothing, and skips the rest.
- `workflow_dispatch` has no inputs. It exists to retry a release whose workflow failed.
- `concurrency` without cancellation serializes two merges in quick succession; the second run finds the tag and does nothing.
- Only the `release` job has `contents: write`.
- The step that reads `release-pending` assigns before it echoes, so a failed lookup fails the job instead of writing an empty version.
