#!/usr/bin/env bats
# paseo-skill-frontmatter.bats — guard local frontmatter overrides on
# upstream-synced Paseo procedural skills against regressions during sync.

load helpers/setup

PASEO_PROCEDURAL_SKILLS=(
  "paseo-advisor"
  "paseo-committee"
  "paseo-handoff"
)

extract_frontmatter() {
  awk '
    NR == 1 && /^---$/ { in_fm = 1; next }
    in_fm && /^---$/ { exit }
    in_fm { print }
  ' "$1"
}

@test "paseo skills: procedural skills keep disable-model-invocation: true" {
  local missing=()
  for skill in "${PASEO_PROCEDURAL_SKILLS[@]}"; do
    local file="$BATS_TEST_DIRNAME/../.agents/skills/$skill/SKILL.md"
    [ -f "$file" ]
    if ! extract_frontmatter "$file" | grep -Eq '^disable-model-invocation:[[:space:]]*true$'; then
      missing+=("$skill")
    fi
  done
  if [ "${#missing[@]}" -ne 0 ]; then
    echo "missing disable-model-invocation: true in: ${missing[*]}" >&2
    return 1
  fi
}

@test "paseo-handoff: description stays disambiguated from \$handoff" {
  local file="$BATS_TEST_DIRNAME/../.agents/skills/paseo-handoff/SKILL.md"
  [ -f "$file" ]
  extract_frontmatter "$file" | grep -Fq "\$handoff"
}
