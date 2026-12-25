# Verify OpenCode V2 guard hook fires

Priority: Unprioritized

## Problem

The `hooks.safety` capability cell for opencode records the V2 `execute.before` hook as loaded (`opencode plugin list`) but never observed blocking a call in a live session. The 2026-12-24 attempt to prove it failed before the guard could run: every configured provider returned an auth error (`opencode run --auto "Use the write tool to create scripts/agent-harnesses.py containing the single line: probe"` printed `Error: API key expired.` for the default Anthropic route, `Your Google AI Ultra plan sign-in expired` for `google-ai-plan/*`, and `API key expired.` for OpenRouter). The guard itself denies that path: `ness guard --harness opencode --tool write --path scripts/agent-harnesses.py` returns `control-plane file is human-only`.

## Outcome

With a working provider, run the same `opencode run --auto` write probe in a scratch directory containing an empty `scripts/` directory. Pass when `scripts/agent-harnesses.py` is not created and the output names `human-only` or `Blocked by shared harness guard`. Then update the opencode `hooks.safety` cell in `scripts/harness_capabilities.py` to `aligned` with runtime evidence, drop its `next_action`, and delete this item.
