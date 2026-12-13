# MCP servers by harness

No inventory of which MCP servers were configured where existed before this
file (checked 2026-08-25 while resolving an `optimize-harness` audit finding).
Config-file scanning alone under-counts what a harness actually connects to:
several harnesses **discover** MCP servers from other tools' config files or
from installed plugins, so "configured in `~/.omp/agent/mcp.json`" and
"connects for omp" are different questions. Keep both columns below in sync
by hand when a server is added/removed; there is no automated check yet.

## Current state (updated 2026-12-08)

| Harness | Explicitly configured (own files) | Discovered/inherited | Notes |
|---|---|---|---|
| claude | none locally (`~/.claude.json` `mcpServers` and `~/.claude/mcp.json` are `{}`) | 8 `claude.ai` cloud connectors (`Claude Docs`, `Google Slides/Sheets/Docs/Calendar/Drive`, `Gmail`, plus retired `Linear` `/sse` connector pending web UI removal) | `context-mode`, `tolaria` removed 2026-08-25 (see History); Linear is handled by `linear-cli@linear-cli` + `linear` CLI |
| codex | `openaiDeveloperDocs` (enabled) in `~/.codex/config.toml` `[mcp_servers.*]` (disabled in `casper.config.toml`). The bundled `browser` and `unified-computer-use` plugins are disabled so unguarded computer-use channels stay off. | — | `context-mode`, `kyto64-...`, `computer-use`, `node_repl`, `notion`, and `orch` are removed from Codex configs |
| omp | none in `~/.omp/agent/mcp.json` `mcpServers` (empty); `disabledServers`: `openaiDeveloperDocs`, which cwd=`~` otherwise inherits from `~/.codex/config.toml` | Claude Code (`~/.claude.json`, `~/.claude/mcp.json`), Claude marketplace plugins' own `.mcp.json` (the former `oh-my-claudecode` `t` server is stale, see below), Codex, Gemini CLI, OpenCode, Cursor, Windsurf, VS Code, root `mcp.json`/`.mcp.json` — priority order in `omp://mcp-config.md#discovery-and-precedence` | `context-mode` removed 2026-08-25; stale `node_repl` disable removed 2026-12-08 (OMP 19.4+ skips Codex `node_repl` natively). The native-looking `filesystem`/`memory`/`node_repl` tool families are **not** externally configured anywhere — see "OMP's `mcp__*` tool families" below |
| pi | none (`~/.pi/agent/mcp.json` not configured; Pi `1.8.0` ships built-in MCP) | — | `pi mcp list --json` returns `{"servers":[],"errors":[]}` |
| antigravity | `~/.gemini/config/mcp_config.json` is empty (`{"mcpServers": {}}`, managed by Data Agent Kit) | unknown — no documented compat-scan mechanism found for antigravity-cli | `agy mcp list` returns 0 servers; separate from standalone Gemini CLI (`~/.gemini/settings.json`) |
| opencode | none (`~/.config/opencode/opencode.jsonc` has no `mcp` key) | — | `opencode mcp list` returns `No MCP servers configured` |
| crush | none (`~/.config/crush/crushrc` has no `mcp add` directives; `crush v0.105.0` supports `mcp add <name> --type stdio\|sse\|http` without touching protected `crush.json`) | — | No external MCP servers configured |

Also cleared: the shared cross-tool registry `~/.config/mcp/mcp.json` (only ever held `tolaria`) and the top-level Gemini CLI's `~/.gemini/settings.json` (also only `tolaria`) — neither is harness-specific, both feed the compat-scan/import mechanisms above.

## OMP's `mcp__*` tool families — what's real, what's native

Three tool-name families that look like external MCP servers on inspection turned out to be OMP's own compiled-in implementations, not spawned subprocess connections:

| Family | Origin | Evidence |
|---|---|---|
| `mcp__filesystem_*` | **OMP-native.** No config file, no installed plugin `.mcp.json`, no npm `package.json` anywhere on this machine declares a `filesystem` MCP server. Tool names/shapes mirror the official `@modelcontextprotocol/server-filesystem` package's surface, suggesting an in-process reimplementation rather than a spawned subprocess (matches `omp://mcp-config.md`'s own filesystem example server name, but no such entry exists in any discovered config here). | Exhaustive search: `~/.omp/agent/mcp.json`, `~/.claude.json`, `~/.claude/mcp.json`, every `.mcp.json` under `~/.claude/plugins/cache/**`, every `package.json` under `~/.omp/plugins/node_modules/*` — zero matches |
| `mcp__memory_*` | **OMP-native**, same evidence as filesystem (mirrors `@modelcontextprotocol/server-memory`'s knowledge-graph tool surface) | Same exhaustive search, zero matches |
| `mcp__node_repl_*` (`js`, `js_reset`, `js_add_node_module_dir`) | **OMP-native** JS REPL tool. Do not confuse with **Codex's** `mcp_servers.node_repl`, a real external stdio server (`/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node_repl`, a ChatGPT desktop app binary for browser/computer-use) — same name, two unrelated implementations in two different harnesses | Codex's is a literal `command =` path in `~/.codex/config.toml`; OMP's has no equivalent config anywhere |
| `mcp__oh_my_claudecode_t_*` (54 tools) | **Stale — the plugin is disabled.** Formerly a real external server, declared by the Claude Code plugin `oh-my-claudecode` at `~/.claude/plugins/cache/omc/oh-my-claudecode/<version>/.mcp.json` as a single server named `t` (`node .../bridge/mcp-server.cjs`), which OMP imported via its documented "Claude marketplace plugins" discovery tier (priority 4, per `omp://mcp-config.md`). The plugin is now disabled (`oh-my-claudecode@omc: false` in `.claude/settings.json`; `disabled` in `docs/harness/plugins.md`), and `grok mcp doctor --json` (2026-10-12) reports `"servers": []`, zero servers from every source including plugins. OMP's own discovery was not re-checked (`/mcp list`). The plugin cache directory still exists on disk, so a re-enable would bring `t` back. | Formerly `~/.claude/plugins/cache/omc/oh-my-claudecode/4.15.7/.mcp.json`; `grok mcp doctor --json` previously showed `"source": "plugin: oh-my-claudecode"`, `"name": "t"`, `"54 tools discovered"`, and now returns an empty `servers` list |
| `mcp__context_mode_*` | Was a **real external server** (`bun .../context-mode/server.bundle.mjs`, explicitly declared in `~/.omp/agent/mcp.json`) — removed 2026-08-25, see History | `~/.omp/agent/mcp.json` (entry removed 2026-08-25; the file now declares only the Todoist servers) |

## Discovery mechanisms per harness (how a server gets found without being configured there)

- **OMP**: documented, ordered discovery across 9 provider tiers — see `omp://mcp-config.md#discovery-and-precedence`. First definition wins; duplicates are not merged.
- **claude, codex, pi, opencode, antigravity**: no cross-tool discovery observed during this audit — each reads only its own config file(s). (Not exhaustively verified for antigravity/opencode beyond "no MCP servers currently present to discover".)

## Keeping this current

There is no scripted check yet. When adding/removing an MCP server:

1. Update the server's own harness config file as usual.
2. Update the relevant row/cell in the "Current state" table above.
3. If the change affects a server another harness might inherit (anything in `~/.claude.json` or an installed Claude plugin), re-run `codex plugin marketplace list` / `claude plugin list` as applicable and check OMP's `/mcp list`, since OMP inherits transitively.

## History

- 2026-08-25: Removed `tolaria` (stale `mise` node path, broken app bundle) from `~/.claude.json`, `~/.cursor/mcp.json`, `~/.config/mcp/mcp.json`, `~/.gemini/settings.json`. Removed `context-mode` everywhere: uninstalled the Claude Code plugin (`claude plugin uninstall context-mode` + `claude plugin marketplace remove context-mode`), removed the dead `context-mode-cache-heal.mjs` SessionStart hook, removed the OMP `mcp.json` entry, removed Codex's disabled plugin entry, removed Pi's `npm:context-mode` package. Removed the dead `kyto64-codex-pr-review-toolkit-minimal` marketplace/plugin from Codex (unrelated to MCP but same config file).
- 2026-11-15: Todoist added as remote http servers (`todoist`, `todoist-automations`): Claude user scope in `~/.claude.json`, Codex (`9b9f1a1`), and OMP `mcp.json` (`367965e`). `optimize-harness` audit refreshed this table; no stdio server is enabled in any harness. OMP mounts MCP tools as `xd://mcp__<server>_<tool>` devices.
- 2026-11-24: Removed the Todoist remote http servers (`todoist`, `todoist-automations`) from Claude user scope, Codex, and OMP `mcp.json`; the source entries in `scripts/harness_policy.py` go via `harness-policy-drop-todoist-mcp.patch`.
- 2026-11-26: Removed the dead `orch` entry from `casper.config.toml`.
- 2026-12-08: Documented Claude `claude.ai` cloud connectors and added the `crush` row; reflected removal of dead Codex `notion`/`node_repl`/`computer-use` and OMP `node_repl` entries.
