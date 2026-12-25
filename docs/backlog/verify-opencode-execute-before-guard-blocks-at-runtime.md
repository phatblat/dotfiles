# Verify opencode execute.before guard blocks at runtime

Priority: Unprioritized

## Problem

`hooks.safety (opencode)` is `partial` in `scripts/harness_capabilities.py`. The V2 `{id, setup}` plugin in `~/.config/opencode/plugins/harness.ts` (`shared-harness-guard`) is verified loaded via `opencode plugin list` and `opencode.log` on opencode v2.6.6, but nobody has observed its `ctx.tool.hook("execute.before", …)` handler fire and block a tool call in a live session.

## Outcome

A live opencode session shows a `ness` deny (and a `prompt` verdict blocking) through the `execute.before` hook, and the `hooks.safety (opencode)` cell moves to `parity="aligned"` with `runtime` evidence citing the opencode version and date, so the item leaves the `## Open Items` section of `just harness-audit`.

## Notes

- Surfaced from the retired GitHub issue phatblat/dotfiles#642 (agent harness parity report).
