#!/usr/bin/env bats
# python-scripts.bats - unit tests for standalone Python scripts under scripts/

load helpers/setup

@test "agy-plugins: lock, drift and install unit tests pass" {
  run python3 "${BATS_TEST_DIRNAME}/test_agy_plugins.py"

  [ "$status" -eq 0 ]
}

@test "cmux-settings: catalog, drift and fix unit tests pass" {
  run python3 "${BATS_TEST_DIRNAME}/test_cmux_settings.py"

  [ "$status" -eq 0 ]
}

@test "audit-ignored-config: unit tests pass" {
  run python3 "${BATS_TEST_DIRNAME}/test_audit_ignored_config.py"

  [ "$status" -eq 0 ]
}

@test "harness-sessions: usage labels, Pi session roots, OMP error classes and cd-prefix signal" {
  run python3 "${BATS_TEST_DIRNAME}/test_harness_sessions.py"

  [ "$status" -eq 0 ]
}

@test "agent-harnesses: a failed --version probe keeps the recorded version and logs no drift" {
  run python3 "${BATS_TEST_DIRNAME}/test_agent_harnesses_probe.py"

  [ "$status" -eq 0 ]
}

@test "harness-drift: CLI probe retries cold OpenCode plugin list" {
  run python3 "${BATS_TEST_DIRNAME}/test_harness_drift.py"

  [ "$status" -eq 0 ]
}

@test "agent-harnesses: Pi settings render and tolerate lastChangelogVersion drift" {
  run python3 "${BATS_TEST_DIRNAME}/test_agent_harnesses_pi_settings.py"

  [ "$status" -eq 0 ]
}

@test "agent-harnesses: verify checks OMP agent frontmatter and zero-prompt RPC readiness" {
  run python3 "${BATS_TEST_DIRNAME}/test_agent_harnesses_verify.py"

  [ "$status" -eq 0 ]
}

@test "flywheel: ledger privacy bound and worst-outcome collapse" {
  run python3 "${BATS_TEST_DIRNAME}/test_flywheel.py"

  [ "$status" -eq 0 ]
}

@test "backlog: slugging, listing, missing-dir and no-overwrite guards" {
  run python3 "${BATS_TEST_DIRNAME}/test_backlog.py"

  [ "$status" -eq 0 ]
}

@test "omp review-wave: prompt contracts, severity normalization and failure isolation" {
  run python3 "${BATS_TEST_DIRNAME}/test_omp_review_wave.py"

  [ "$status" -eq 0 ]
}

@test "home-spec: file-linked skill directory-symlink guard unit tests pass" {
  run python3 "${BATS_TEST_DIRNAME}/test_home_spec.py"

  [ "$status" -eq 0 ]
}
