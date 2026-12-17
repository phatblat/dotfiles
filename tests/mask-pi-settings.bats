#!/usr/bin/env bats
# mask-pi-settings.bats - mask-pi-settings.sh (git clean filter for .pi/agent/settings.json)
#
# The filter is `required = true`, so a non-zero exit breaks `git add`/`git status`.
# It deletes top-level `lastChangelogVersion` while preserving all other keys
# and emitting a trailing newline even when Pi writes without one.

MASK="${MASK_PI_SETTINGS_SCRIPT:-${BATS_TEST_DIRNAME}/../scripts/mask-pi-settings.sh}"

@test "mask-pi-settings: deletes lastChangelogVersion and preserves other keys" {
  run "$MASK" <<'EOF'
{
  "compaction": {
    "enabled": true
  },
  "defaultModel": "gpt-5.6-sol",
  "defaultProvider": "openai-codex",
  "extensions": [
    "~/.pi/agent/extensions/harness.ts"
  ],
  "lastChangelogVersion": "1.10.0",
  "theme": "dark"
}
EOF

  [ "$status" -eq 0 ]
  echo "$output" | jq -e 'has("lastChangelogVersion") | not'
  echo "$output" | jq -e '.defaultModel == "gpt-5.6-sol" and .defaultProvider == "openai-codex"'
  echo "$output" | jq -e '.compaction.enabled == true and .theme == "dark"'
  echo "$output" | jq -e '.extensions == ["~/.pi/agent/extensions/harness.ts"]'
}

@test "mask-pi-settings: preserves trailing newline even when input lacks one" {
  out="${BATS_TEST_TMPDIR}/settings.json"
  printf '%s' '{"defaultModel":"gpt-5.6-sol","lastChangelogVersion":"1.10.0","theme":"dark"}' | "$MASK" > "$out"

  [ -s "$out" ]
  [ "$(tail -c 1 "$out" | wc -l | tr -d ' ')" -eq 1 ]
  jq -e 'has("lastChangelogVersion") | not' "$out"
  jq -e '.defaultModel == "gpt-5.6-sol" and .theme == "dark"' "$out"
}

@test "mask-pi-settings: input without lastChangelogVersion passes through unchanged" {
  run "$MASK" <<'EOF'
{"defaultModel":"gpt-5.6-sol","theme":"dark"}
EOF

  [ "$status" -eq 0 ]
  echo "$output" | jq -e '. == {defaultModel: "gpt-5.6-sol", theme: "dark"}'
}

@test "mask-pi-settings: idempotent on its own output and churn-resistant across versions" {
  v1='{"defaultModel":"gpt-5.6-sol","lastChangelogVersion":"1.7.0","theme":"dark"}'
  v2='{"defaultModel":"gpt-5.6-sol","lastChangelogVersion":"1.10.0","theme":"dark"}'

  once="$(printf '%s' "$v1" | "$MASK")"
  twice="$(printf '%s' "$once" | "$MASK")"
  bumped="$(printf '%s' "$v2" | "$MASK")"

  [ "$once" = "$twice" ]
  [ "$once" = "$bumped" ]
}

@test "mask-pi-settings: empty stdin yields empty output and exit 0" {
  run "$MASK" < /dev/null

  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "mask-pi-settings: invalid JSON exits non-zero" {
  run "$MASK" <<'EOF'
{not json
EOF

  [ "$status" -ne 0 ]
}

@test "mask-pi-settings: array-root input exits non-zero" {
  run "$MASK" <<'EOF'
[1,2]
EOF

  [ "$status" -ne 0 ]
}
