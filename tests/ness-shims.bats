#!/usr/bin/env bats

load helpers/setup

@test "ness policy corpus and harness shims pass conformance suite" {
  run python3 "${BATS_TEST_DIRNAME}/test_ness_shims.py"
  [ "$status" -eq 0 ]
  # A missing binary makes unittest skip and exit 0; surface it as a bats skip.
  if [[ "$output" == *"skipped="* ]]; then
    skip "ness binary not installed (run: just ness-install)"
  fi
}

@test "pi TypeScript guard extension passes behavioral fail-closed tests" {
  command -v bun >/dev/null || skip "bun is not installed"
  run bun test "${BATS_TEST_DIRNAME}/pi-harness-extension.test.ts"
  [ "$status" -eq 0 ]
}

@test "opencode TypeScript guard plugin passes behavioral fail-closed tests" {
  command -v bun >/dev/null || skip "bun is not installed"
  run bun test "${BATS_TEST_DIRNAME}/opencode-harness-plugin.test.ts"
  [ "$status" -eq 0 ]
}
