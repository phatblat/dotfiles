# Accept ness as the only Antigravity gate

## Issue

Antigravity (`agy`) runs with `toolPermission: always-proceed`, `permissionPreset: AGENT_PERMISSION_PRESET_TURBO`, `enableTerminalSandbox: false`, and `nonWorkspaceFileAccessPolicy: AGENT_SETTING_POLICY_ALLOW`. Its bundled `agy-customizations/docs/hooks.md` ("Error Handling") says hook timeouts, non-zero exits, and missing scripts "are logged and fail open". `harness-guard.sh` `exec`s ness, so after the exec a ness crash, or a run past the 10 s timeout in `hooks.json`, lets the tool call proceed. The `permissions.allow` list in `~/.gemini/antigravity-cli/settings.json` has no effect under `always-proceed`, and the generated guard header claims the guard "fails closed" even though that holds only until the exec.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- The `PreToolUse` hook in the shared adapter is the only enforcement point; agy has no native deny rules beyond the permission mode and the terminal sandbox.
- Over 5,711 OMP guard verdicts the guard measured p99 1,927 ms and max 4,870 ms with zero timeouts (see the closed items in the optimize-harness harness map), so the 10 s timeout is not close.
- `scripts/agent-harnesses.py` is control plane; correcting the generated header is a human-applied patch.

## Argument

Keep `always-proceed` and TURBO, and treat ness as the only gate. **Chosen.** The fail-open path needs a ness crash or a stall beyond the timeout, and there is no measurement showing either happens. Prompting or sandboxing adds friction on every call to cover an unobserved failure.

Enable `enableTerminalSandbox`. **Rejected:** it changes what agy can reach for all work, not only for the unguarded path, and nothing shows the unguarded path is exercised.

Switch to `toolPermission: agent-decides` and keep the allowlist. **Rejected:** the model, not the policy, would decide what runs, which weakens the guarantee the allowlist was meant to give.

## Architectural Decision

1. Keep `toolPermission: always-proceed` and the TURBO preset.
2. Delete the inert `permissions.allow` list from the live and tracked `settings.json`.
3. Correct the header comment of the generated `harness-guard.sh` so it states the post-exec fail-open behavior.
4. Record the permissions capability cell for antigravity as having no native rules.

## Consequences

- A ness crash or stall after the exec is an ungated call.
- Revisit this decision if an agy guard log row shows a timeout or a non-zero ness exit.

## Positions

- **`enableTerminalSandbox: true`.** Rejected, see Argument.
- **`toolPermission: agent-decides` with the allowlist kept.** Rejected, see Argument.

## Errata
