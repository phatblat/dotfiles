#!/usr/bin/env bats

load helpers/setup

@test "CI mise-action jobs define MISE_ENABLE_TOOLS matching install_args" {
    command_exists yq || skip "yq not installed"

    checked=0
    for wf in "$HOME"/.github/workflows/*.yml; do
        [ -f "$wf" ] || continue
        while IFS= read -r job; do
            [ -n "$job" ] || continue
            install_args="$(yq -r ".jobs[\"$job\"].steps[] | select(.uses? // \"\" | test(\"^jdx/mise-action@\")) | .with.install_args // \"\"" "$wf")"
            [ -n "$install_args" ] || continue
            checked=$((checked + 1))

            enable_tools="$(yq -r ".jobs[\"$job\"].env.MISE_ENABLE_TOOLS // \"\"" "$wf")"
            if [ -z "$enable_tools" ]; then
                echo "Missing MISE_ENABLE_TOOLS in $wf job '$job'" >&2
                return 1
            fi

            expected="$(printf '%s\n' "$install_args" | tr ' ' '\n' | sed '/^$/d' | sort)"
            actual="$(printf '%s\n' "$enable_tools" | tr ',' '\n' | sed '/^$/d' | sort)"
            if [ "$expected" != "$actual" ]; then
                echo "MISE_ENABLE_TOOLS mismatch in $wf job '$job'" >&2
                diff -u <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") >&2 || true
                return 1
            fi
        done < <(yq -r '.jobs | keys | .[]' "$wf")
    done

    [ "$checked" -ge 3 ]
}
