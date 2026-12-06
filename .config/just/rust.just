# rust — toolchain management and the ness compiled guard (phatblat/ness)

# renovate: datasource=github-releases depName=phatblat/ness
ness_version := "0.5.0"

# Installs the Rust toolchain and llvm-tools component
[group('rust')]
[script]
install-rust-deps:
    set -euo pipefail
    if ! command -v rustup >/dev/null 2>&1; then
        curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain stable
    fi
    rustup toolchain install stable
    rustup component add llvm-tools --toolchain stable

# Update Rust toolchains
[group('rust')]
[script]
update-rust:
    set -euo pipefail
    rustup update

# Remove non-default Rust toolchains except stable and unpinned nightly
[group('rust')]
[script]
clean-rust:
    set -euo pipefail
    in_section=false
    rustup show | while IFS= read -r line; do
        if [[ "$line" == "installed toolchains" ]]; then
            in_section=true
            continue
        fi
        if [[ "$line" == "active toolchain" ]]; then
            break
        fi
        if ! $in_section || [[ "$line" == -* ]] || [[ -z "$line" ]]; then
            continue
        fi
        toolchain="${line%% *}"
        if [[ "$line" == *"(default)"* ]] || [[ "$toolchain" == stable-* ]] || { [[ "$toolchain" == nightly-* ]] && [[ ! "$toolchain" =~ ^nightly-[0-9] ]]; }; then
            echo "keeping: $toolchain"
            continue
        fi
        echo "removing: $toolchain"
        rustup toolchain uninstall "$toolchain"
    done

# Installs the pinned ness compiled guard (phatblat/ness) to ~/.local/bin via cargo-binstall and verifies it against dotfiles policy and shims
[group('rust')]
[script]
ness-install:
    set -euo pipefail
    mkdir -p "{{ env("HOME") }}/.local/bin"
    cargo binstall \
        --git https://github.com/phatblat/ness \
        --version "{{ ness_version }}" \
        --install-path "{{ env("HOME") }}/.local/bin" \
        --no-symlinks \
        --locked \
        --no-confirm \
        ness
    NESS_REQUIRE_INSTALLED=1 NESS_BIN="{{ env("HOME") }}/.local/bin/ness" \
        bats --print-output-on-failure "{{ justfile_directory() }}/tests/ness-shims.bats"

# Bumps ness_version in .config/just/rust.just and installs the new release (human-only; rust.just is control plane)
[group('rust')]
[script]
upgrade-ness version:
    set -euo pipefail
    raw="{{ version }}"
    ver="${raw#v}"
    python3 -c '
    import pathlib, re, sys
    p = pathlib.Path(sys.argv[1])
    new, count = re.subn(r"(?m)^ness_version := \"[^\"]+\"$", f"ness_version := \"{sys.argv[2]}\"", p.read_text())
    if count != 1:
        raise SystemExit(f"expected 1 ness_version line, replaced {count}")
    p.write_text(new)
    ' "{{ justfile_directory() }}/.config/just/rust.just" "$ver"
    just ness-install

# Validates the active policy (~/.config/ness/policy.toml) and prints the verdict diff against it (agent-runnable; `ness policy apply` is human-only)
[group('rust')]
ness-policy-check:
    {{ env("HOME") }}/.local/bin/ness policy check
