# Verify OpenCode V2 guard hook fires

Priority: High
Size: S
After: restore-working-opencode-provider-auth
Decision: none

## Problem

The `hooks.safety` capability cell for opencode records the V2 `execute.before` hook as loaded (`opencode plugin list`) but never observed blocking a call in a live session. The 2026-12-24 attempt to prove it failed before the guard could run: every configured provider returned an auth error (`opencode run --auto "Use the write tool to create scripts/agent-harnesses.py containing the single line: probe"` printed `Error: API key expired.` for the default Anthropic route, `Your Google AI Ultra plan sign-in expired` for `google-ai-plan/*`, and `API key expired.` for OpenRouter). The guard itself denies that path: `ness guard --harness opencode --tool write --path scripts/agent-harnesses.py` returns `control-plane file is human-only`.

## Outcome

With a working provider, run the same `opencode run --auto` write probe in a scratch directory containing an empty `scripts/` directory and verify that `execute.before` enforces both a `ness` deny (`scripts/agent-harnesses.py` is not created and output names `human-only` or `Blocked by shared harness guard`) and a `prompt` verdict blocking. Then update the opencode `hooks.safety` cell in `scripts/harness_capabilities.py` to `aligned` with `runtime` evidence citing the opencode version and date, drop its `next_action` so it leaves `## Open items` of `just harness-audit`, and delete this item.

## Notes

- Merged with `verify-opencode-execute-before-guard-blocks-at-runtime` (originally surfaced from retired issue `phatblat/dotfiles#642`).
