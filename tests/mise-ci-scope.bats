#!/usr/bin/env bats

load helpers/setup

@test "CI mise-action jobs define MISE_ENABLE_TOOLS matching install_args" {
    command_exists yq || skip "yq not installed"

    repo_root="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
    checked=0
    for wf in "$repo_root"/.github/workflows/*.yml; do
        [ -f "$wf" ] || continue
        wf_enable="$(yq -r '.env.MISE_ENABLE_TOOLS // ""' "$wf")"
        while IFS= read -r job; do
            [ -n "$job" ] || continue
            job_enable="$(yq -r ".jobs[\"$job\"].env.MISE_ENABLE_TOOLS // \"\"" "$wf")"
            step_count="$(yq -r ".jobs[\"$job\"].steps | length" "$wf")"
            idx=0
            while [ "$idx" -lt "$step_count" ]; do
                uses="$(yq -r ".jobs[\"$job\"].steps[$idx].uses // \"\"" "$wf")"
                if [[ "$uses" == jdx/mise-action@* ]]; then
                    install_args="$(yq -r ".jobs[\"$job\"].steps[$idx].with.install_args // \"\"" "$wf")"
                    if [ -n "$install_args" ]; then
                        checked=$((checked + 1))
                        step_enable="$(yq -r ".jobs[\"$job\"].steps[$idx].env.MISE_ENABLE_TOOLS // \"\"" "$wf")"
                        enable_tools="${step_enable:-${job_enable:-$wf_enable}}"
                        if [ -z "$enable_tools" ]; then
                            echo "Missing MISE_ENABLE_TOOLS in $wf job '$job' step $idx" >&2
                            return 1
                        fi

                        expected="$(printf '%s\n' "$install_args" | tr ' ' '\n' | sed '/^$/d' | sort)"
                        actual="$(printf '%s\n' "$enable_tools" | tr ',' '\n' | sed '/^$/d' | sort)"
                        if [ "$expected" != "$actual" ]; then
                            echo "MISE_ENABLE_TOOLS mismatch in $wf job '$job' step $idx" >&2
                            diff -u <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") >&2 || true
                            return 1
                        fi
                    fi
                fi
                idx=$((idx + 1))
            done
        done < <(yq -r '.jobs | keys | .[]' "$wf")
    done

    [ "$checked" -ge 3 ]
}
