# Update Claude Paseo hook count in harness-map

## Problem

`.claude/settings.json` now configures six `PASEO_TERMINAL_ID` hooks (`Notification`, `PostToolUse`, `SessionEnd`, `Stop`, `StopFailure`, and `UserPromptSubmit`), while `.agents/skills/optimize-harness/references/harness-map.md` still states `Claude's five PASEO_TERMINAL_ID hooks are live`.

## Outcome

`.agents/skills/optimize-harness/references/harness-map.md` reflects the live `PASEO_TERMINAL_ID` hook count in `.claude/settings.json` (`six`, or lists the hook events directly without a brittle count).

## Notes

- Surfaced as an observation during review of `phatblat/dotfiles#684` (`PostToolUse` added in `.claude/settings.json`).
