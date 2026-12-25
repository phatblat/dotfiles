# Decide Codex permission rule generation

Priority: Medium
Size: S
Decision: none

## Problem

`permissions.rules (codex)` is `partial` in `scripts/harness_capabilities.py`. Codex's `prefix_rule` entries in `~/.codex/rules/default.rules` are hand-maintained native allowlists, not rendered from `scripts/harness_policy.py`. `harness_policy.py` and `scripts/agent-harnesses.py` are `[control_plane]`, so generating `~/.codex/rules/*.rules` is a human-gated change.

## Outcome

A decision record under `docs/decisions/` chooses between rendering `~/.codex/rules/*.rules` from `harness_policy.py` and recording native hand-maintenance as `aligned` (or a permanent divergence), and the `permissions.rules (codex)` cell reflects it so it leaves `## Open items` of `just harness-audit`.

## Notes

- The Antigravity half of the original item (`decide-codex-and-antigravity-permission-rule-generation`) was resolved by [2026-12-24-accept-ness-as-the-only-antigravity-gate](../decisions/2026-12-24-accept-ness-as-the-only-antigravity-gate.md), which removed `permissions.allow` and moved `permissions.rules (antigravity)` to `absent`.
- Codex's `workspace-hardened` read denies leave `~/.config/gh/hosts.yml` readable because `gh` fails without it; any rendered rules must keep that exception.
- Deferred, not settled, by [2026-12-10-clear-harness-parity-audit-open-items](../decisions/2026-12-10-clear-harness-parity-audit-open-items.md).
- Surfaced from the retired GitHub issue `phatblat/dotfiles#642` (agent harness parity report).
