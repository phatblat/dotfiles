# Restore working OpenCode provider auth

Priority: High

## Problem

Every configured provider in OpenCode returned an authentication error during the 2026-12-24 runtime probe (`Error: API key expired.` on the default Anthropic route and OpenRouter, `Your Google AI Ultra plan sign-in expired` on `google-ai-plan/*`), blocking live verification of OpenCode's V2 `execute.before` safety guard hook.

## Outcome

At least one configured provider in OpenCode authenticates cleanly via `opencode auth login` (or refreshed credentials in `~/.env`), a trivial `opencode run --auto` prompt completes without an auth error, and this item is deleted to unblock [verify-opencode-v2-guard-hook-fires](verify-opencode-v2-guard-hook-fires.md).

## Notes

Owner action: an autonomous run never takes this item; delete it once done.
