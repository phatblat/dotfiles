#!/usr/bin/env bats

load helpers/setup

@test "ness policy corpus and harness shims pass conformance suite" {
  run python3 "${BATS_TEST_DIRNAME}/test_ness_shims.py"
  [ "$status" -eq 0 ]
}
