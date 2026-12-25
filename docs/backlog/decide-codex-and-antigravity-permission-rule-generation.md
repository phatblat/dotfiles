# Decide Codex and Antigravity permission rule generation

Priority: Unprioritized

## Problem

`permissions.rules (codex)` and `permissions.rules (antigravity)` are `partial` in `scripts/harness_capabilities.py`. Codex's `prefix_rule` entries in `~/.codex/rules/default.rules` and Antigravity's `permissions.allow` in `~/.gemini/antigravity-cli/settings.json` are hand-maintained native allowlists, not rendered from `scripts/harness_policy.py`. The registry asks for one shared decision covering both cells. `harness_policy.py` and `scripts/agent-harnesses.py` are `[control_plane]`, so generating either file is a human-gated change.

## Outcome

A decision record under `docs/decisions/` chooses between rendering both allowlists from `harness_policy.py` and recording native hand-maintenance as `aligned` (or a permanent divergence), and both cells reflect it so neither appears in `## Open Items` of `just harness-audit`.

## Notes

- Codex's `workspace-hardened` read denies leave `~/.config/gh/hosts.yml` readable because `gh` fails without it; any rendered rules must keep that exception.
- Deferred, not settled, by `docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md`.
- Surfaced from the retired GitHub issue phatblat/dotfiles#642 (agent harness parity report).
