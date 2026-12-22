#
# justfile for ~phatblat
#
# Recipes live in one fragment per domain under .config/just/, imported below;
# each fragment's group name is its file stem. backlog.just is the exception:
# it is loaded as a `mod`, so its recipes stay namespaced as `just backlog <recipe>`.
# This file holds only settings, cross-fragment variables, and the lifecycle
# recipes that fan out across fragments. `just --list` is still the flat,
# grouped index of everything.
#

export PATH := env("PATH") + ":" + (env("HOME") / ".local" / "bin")

set ignore-comments

set script-interpreter := ['bash', '-eu']

set unstable

# Bun dependency trees installed from tracked package.json manifests; installed by
# install-bun-deps (omp.just), purged by clean-deps (clean.just)

bun_manifest_dirs := '.omp/plugins'

import '.config/just/agents.just'
import '.config/just/brew.just'
import '.config/just/claude.just'
import '.config/just/clean.just'
import '.config/just/cmux.just'
import '.config/just/git.just'
import '.config/just/home.just'
import '.config/just/macos.just'
import '.config/just/mise.just'
import '.config/just/nix.just'
import '.config/just/omp.just'
import '.config/just/python.just'
import '.config/just/rust.just'

# Lists open backlog items and files new ones
[group('backlog')]
mod backlog '.config/just/backlog.just'

alias bl := backlog
alias fmt := format
alias i := deps
alias od := outdated
alias up := upgrade

# Default recipe, lists available recipes
[default]
_default:
    @just --list

#
# configuration group recipes
#

# Installs tools using mise
[group('configuration')]
deps: _check-github-token install-brew install-gh-extensions install-bun-deps install-rust-deps git-filters git-hooks
    mise install

# Runs every hk fix step over all tracked files (steps live in hk.pkl)
[group('configuration')]
format:
    hk fix --all

# Lists dependencies installed by deps or moved by upgrade that have newer versions available (refreshes the Homebrew index via brew update, but changes no installed version)
[group('configuration')]
outdated: _check-github-token outdated-mise update-brew outdated-gh-extensions omp-plugins-outdated outdated-uv
    # rustup check exits 100 when updates exist; any other non-zero is a real failure
    rustup check || [ $? -eq 100 ]

# Upgrades every dependency source that outdated reports
[group('configuration')]
upgrade: upgrade-mise upgrade-mise-tools-commit update-brew upgrade-brew upgrade-gh-extensions omp-plugins-update update-rust upgrade-uv-tools

# Purges caches, build output, dependency trees, and home directory clutter
[group('configuration')]
clean: clean-rust clean-caches clean-tool-caches clean-worktrees clean-build clean-deps
    rm -f "$HOME/Library/Application Support/default.store"*
    rm -f $HOME/*.hprof
    rm -f $HOME/.claude.json.backup.*
    rm -f $HOME/.zcompdump.DTO-*

#
# build group recipes
#

# Every tool or artifact generated from checked-in source belongs here: add its
# build step as a dependency so a single `just build` reproduces every output.
# Rebuilds every output generated from checked-in source
[group('build')]
build: generate

# Regenerates harness artifacts and OMP profile configs
[group('build')]
generate: harness-generate generate-omp-profiles home-spec

# Regenerates artifacts and formats the result; run after generator/source edits
[group('build')]
fix: generate agentlink-apply format

#
# checks group recipes
#

# Runs lint, type checks, harness parity checks, and bats tests (including ness shim conformance)
[group('checks')]
check: lint typecheck-python check-spelling harness-check agy-plugins-check agentlink-check home-spec-check test

# CI: check.yml (lint job)
# Runs every hk check step over all tracked files (steps live in hk.pkl)
[group('checks')]
lint:
    hk check --all

# Checks spelling with typos
[group('checks')]
check-spelling:
    mise exec -- typos

# Runs system diagnostics using mise and homebrew
[group('checks')]
doctor:
    mise doctor
    brew doctor
    just home-status
    claude doctor

#
# tests group recipes
#

# CI: check.yml (test job)
# Runs bats tests in parallel across files; `just test abort` fails fast in parallel
[group('tests')]
[script]
test mode="parallel":
    echo "Running tests..."
    orig_home="$HOME"
    export MISE_DATA_DIR="${MISE_DATA_DIR:-$orig_home/.local/share/mise}"
    export MISE_STATE_DIR="${MISE_STATE_DIR:-$orig_home/.local/state/mise}"
    export NESS_BIN="${NESS_BIN:-$orig_home/.local/bin/ness}"
    export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false
    export HOME="{{ justfile_directory() }}"
    eval "$(mise activate bash)"
    [[ -d /nix/var/nix/profiles/default/bin ]] && export PATH="$PATH:/nix/var/nix/profiles/default/bin" || true
    [[ -d "${orig_home}/.nix-profile/bin" ]] && export PATH="$PATH:${orig_home}/.nix-profile/bin" || true
    # Tests within a file share fixtures (generated docs, SIGINT timing),
    # so parallelize across files only -- within-file parallelism races.
    # Fall back to a literal count: an empty --jobs makes bats run 0 tests.
    jobs=$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)
    case "{{ mode }}" in
    parallel)
        bats --print-output-on-failure --jobs "$jobs" --no-parallelize-within-files --parallel-binary-name rush {{ justfile_directory() }}/tests/
        ;;
    abort)
        # --abort makes bats pass --halt now,fail=1 to the parallel runner;
        # scripts/bats-rush-parallel translates --halt into rush --stop-on-error.
        bats --print-output-on-failure --abort --jobs "$jobs" --no-parallelize-within-files --parallel-binary-name "{{ justfile_directory() }}/scripts/bats-rush-parallel" {{ justfile_directory() }}/tests/
        ;;
    *)
        echo "Unknown mode '{{ mode }}' (expected: parallel, abort)" >&2
        exit 2
        ;;
    esac
