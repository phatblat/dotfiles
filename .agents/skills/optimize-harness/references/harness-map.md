# Harness Map

Per-harness CLI binary, config root, files worth reading, session store, and
known gotchas for `optimize-harness`. Session-store record schemas live in
`docs/agent-session-transcripts.md`; this file is the audit-focused
counterpart — where to look and what has already been investigated.

## claude

- CLI: `claude`. Config root: `~/.claude`.
- Files worth reading: `~/.claude/settings.json` (hooks, permissions,
  enabledPlugins), `~/.claude/hooks/scripts/`,
  `~/.claude/projects/*/settings.json` (project-level allowlists promotable
  to global), `~/.claude/logs/tool-failures.log`,
  `~/.claude/logs/permission-denied.log`.
- Session store: `~/.claude/projects/*/*.jsonl` — see
  `docs/agent-session-transcripts.md#claude`.

### Permission command families investigated

- Git operations: `status`, `branch`, `log`, `diff`, `fetch`, `checkout`,
  `push`, `commit`, `pull`, `rev-list`, `ls-remote`, `rev-parse`, `show`,
  `remote`, `symbolic-ref`, `merge`, `rebase`, `stash`, `tag`.
- GitHub CLI: `pr` (list/create/view/merge/edit), `api`, `run`
  (list/view), `issue`.
- Build tools: `just`, `make`, `cargo`, `go`, `npm`, `pnpm`, `yarn`, `pip`,
  `poetry`.
- Search/nav: `find`, `ls`, `wc`, `grep`, `rg`, `sg`, `fd`, `tree`, `file`,
  `stat`, `head`, `tail`.
- Utilities: `date`, `python3`, `jq`, `yq`, `sed`, `awk`, `sort`, `uniq`,
  `tr`, `cut`, `basename`, `dirname`.
- Mise: `ls`, `search`, `use`, `install`, `current`.

Cross-reference against `~/.claude/logs/tool-failures.log` for patterns —
commands that failed due to permission denial or indicate frequent use.

## codex

- CLI: `codex`. Config root: `~/.codex`.
- Files worth reading: `~/.codex/config.toml`, `~/.codex/hooks.json`,
  `~/.codex/hooks/scripts/`, `.agents/skills/*/agents/openai.yaml`
  (`policy.allow_implicit_invocation`, `dependencies.tools`).
- Session store: `~/.codex/sessions/**/rollout-*.jsonl` — see
  `docs/agent-session-transcripts.md#codex`.
- `CODEX_HOME` env override confirmed present in `codex --help`.

## opencode

- CLI: `opencode`. Config root: `~/.config/opencode`.
- Files worth reading: `opencode.jsonc` config, plugin hooks,
  `~/.config/opencode/commands/`. Skills load natively from `~/.agents/skills/`.
- Session store: SQLite `~/.local/share/opencode/opencode.db` — see
  `docs/agent-session-transcripts.md#opencode`. Local message/part volume is
  characteristically tiny relative to session count; treat that as low
  coverage, not as opencode features being unused.

## pi

- CLI: `pi`. Config root: `~/.pi/agent`.
- Files worth reading: effective Pi settings (user agent directory plus a
  trusted project `.pi/settings.json`), local skill/extension adapters.
- Session store: `~/.pi/agent/sessions/*.jsonl` — see
  `docs/agent-session-transcripts.md#pi`.
- `PI_CODING_AGENT_SESSION_DIR` then `PI_CODING_AGENT_DIR` env overrides
  confirmed present.

## omp

- CLI: `omp`. Config root: `~/.omp/agent`.
- Files worth reading: `~/.omp/agent/config.yml` (`tools.approval`),
  `~/.omp/agent/agents/` (generated agent wrappers), `~/.omp/agent/mcp.json`.
- Session store: `~/.omp/agent/sessions/**/*.jsonl` (recursive — nested
  subagent transcripts sit beside the parent at variable depth) — see
  `docs/agent-session-transcripts.md#omp`.
- `OMP_PROFILE`, then `PI_CODING_AGENT_DIR`, then `PI_CONFIG_DIR`, then
  `XDG_DATA_HOME` env overrides confirmed present, in that precedence
  order.
- The guard log stops at 2026-10-30T13:24Z because `disabledExtensions` lists
  `hook:pre:harness-guard:harness-guard.ts` in `~/.omp/agent/config.yml` and every profile
  config (`b47ea03`). Only when that entry is absent does a newest guard row older than the
  newest OMP session mean the hook failed to load (2026-10-25, `af41d4e` broke the parse of
  `hooks/pre/harness-guard.ts`); then check
  `bun build --no-bundle --target=bun ~/.omp/agent/hooks/pre/harness-guard.ts` first (the
  hk `ts-parse` step catches this in `just lint`).
- Task subagents drop every `AGENTS.md` (including `~/.omp/agent/AGENTS.md`) and
  `APPEND_SYSTEM.md` but receive `~/.omp/agent/RULES.md` (`omp://context-files.md`). Rules
  helpers must follow belong in `RULES.md`.
- The dotfiles repo tracks `.omp/AGENTS.md -> ../AGENTS.md` so OMP's `native` provider (priority 100)
  wins the depth-0 context slot. Without it, `.claude/CLAUDE.md` (`claude`, 80) shadowed the repo's
  `AGENTS.md` inside the repo (2026-11-15). In `~`, `.claude/CLAUDE.md` still wins; unresolved.

## antigravity

- CLI: `agy`. Config root: `~/.gemini` plus the generated adapter at
  `~/.agents/harness/adapters/antigravity`.
- Session store: `~/.gemini/antigravity-cli/history.jsonl` only — see
  `docs/agent-session-transcripts.md#antigravity`.
  `~/.gemini/antigravity-cli/conversations/*.pb` is protobuf with no
  published schema and is on the guard's protected-path list
  (`[protected_paths]` in `~/.config/ness/policy.toml`); transcript bodies there
  are permanently out of audit coverage.

## Investigated and closed (do not re-flag)

Each entry below was checked against primary evidence on 2026-09-22. Re-open one only
with new measurements, not with a fresh reading of the same config.

- **Guard timeout is not a source of bash errors.** The 2026-09-07 audit added verdict
  logging to `~/.omp/agent/logs/harness-guard.log` to separate "ness denied or timed out"
  from "the command failed". Answer, over 5,711 verdicts from 2026-09-07 to 2026-09-22:
  p50 13ms, p95 233ms, p99 1,927ms, max 4,870ms, zero verdicts at the 5,000ms
  `GUARD_TIMEOUT_MS`, and zero fail-closed rows. Do not recommend raising the timeout
  without a log row that actually hits it.
- **Triaging a guard denial needs a call-ID join, not a timestamp window.** The guard log
  records the reason but not the command. Join each errored `toolResult` to its
  `toolCall` by `toolCallId` inside one session file; nearest-timestamp correlation
  mislabels roughly 15% of denials.
- **OMP agent wrappers in `~/.omp/agent/agents/` are intentional pointers**, not stubs.
  Each carries name/description frontmatter and directs the agent to read the full
  profile at `~/.agents/harness/agents/<name>.toml`. Generated by `render_omp_agent()`.
- **2026-11-08 OMP runs without the ness guard by user decision.** `b47ea03` disabled the
  hook and `e973fdf` dropped the per-command `rm` prompt rules, so the effective policy is
  `approvalMode: yolo` + `sudo *` deny + `gitGuard: true`. The `hooks.safety` OMP cell is
  `partial` and its probe passes while the disable stands. Flag only a change to that state.
- **`just audit-ignored-config` lives in `.config/just/agents.just`**, imported by the
  checkout's `justfile` (`~/dev/dotfiles`; `~/justfile` no longer exists). Grepping the
  justfile alone reports it missing.
- **Claude's six `PASEO_TERMINAL_ID` hooks are live**, not stale: Paseo is installed at
  `/Applications/Agents/Paseo.app` with a running daemon under `~/.paseo/`.
- **`hub` p95 of 600,003ms, `ask` p95 of ~84 minutes, `wait` p95 of 361s, and `eval` p95 of 66s are
  blocking-wait ceilings, human think time, or long-running work, not tool latency. Exclude blocking
  or long-running tools from latency findings.
- **`context-mode` was removed 2026-08-25** (`docs/mcp-servers.md`, History) and has zero
  hits across all 7 MCP config files, `claude plugin list`, and the marketplace list. Do
  not re-flag `ctx7` (Context7's docs CLI) as a context-mode remnant — different tool,
  similar name.
- **Codex `~/.codex/auth.json` is not tracked in git** and carries no OAuth tokens into a
  commit. A prior audit pass flagged this as Critical; `git ls-files` shows it untracked
  and `git check-ignore -v` resolves it to `.gitignore:112:.codex/*`. Verify with both
  commands before flagging a credential file as tracked — do not infer tracked status
  from the file's existence or its content alone.
- **OMP's raw bash error rate is not a config defect.** Of the errors behind the
  2026-09-07 finding ("6.2% error rate needs a config fix"), the only config-caused share
  was the guard false positives fixed above (157 denials). The rest is agent behavior:
  88 `git` pathspec misses, 117 non-zero exits with no output (e.g. `grep` exit 1), 152
  `read` path-not-found. Re-measure the guard-caused share after the ness patch before
  treating the remainder as a harness problem.

- **2026-10-23 ness false-positive denials fixed by the four `fix(policy)` commits.** Replay counts:
  rm 56/78, `sk-` 60/77, wiper words 7/12. The remaining denials target non-temp paths, include real
  secrets, or put the command in command position.
- **2026-10-23 "ness is not installed" rows after 2026-10-10 were a missing session cwd**, fixed in the
  OMP hook (`fix(omp)`). The 2026-10-04 rows predate the atomic install `43f9c80`.
- **2026-10-23 the 6 "policy … is not applied" rows on 2026-10-21T03Z** were the one-time bootstrap
  before the first `ness policy apply`.
- **2026-10-23 OMP edit `stale_anchor` (75/1,231) and read/grep/glob `not_found` are agent behavior,
  not config.** The `bashInterceptor` half of this item was reopened on 2026-11-15 (see below).
- **2026-10-23 Claude hook cost and cache misses** came from a window (2026-08-11→2026-10-12, 5 files,
  4 sessions) that predates `2f1ad49`, `9c7bd68`, `f50baf2`, and `449ae20`. Re-measure only after new
  Claude sessions.
- **2026-10-23 Codex (one October rollout, 2026-10-10) and Pi (0 files in the window) are genuinely
  inactive.**
- **2026-10-23 aborted turns are OMP `session_exit` signals and OpenCode message errors, never Claude.**
  The scanner now groups them by harness.
- **2026-10-25 OMP edit `stale_anchor` over the full 30-day window is 295/4,026 (7.3%)**, against
  75/1,231 (6.1%) on the capped 2026-10-23 scan: the same rate, still agent behavior.
- **2026-10-25 guard denials logged after the 2026-10-23 fixes** (2026-10-20→10-24) are
  control-plane writes, `Dangerous command pattern` (10), and one 10-second burst of 8
  `policy.toml: TOML parse error` rows at 2026-10-24T21:27Z right after a policy apply;
  `ness policy active` reports the policy verified.
- **2026-10-25 `~/.claude/settings.local.json` is the dotfiles project's local settings** (repo
  root is `~`), so its 7 LSP `false` overrides apply only to Claude sessions in `~`;
  `docs/harness/plugins.md` correctly reports the user-level state.
- **2026-10-25 `~/.gemini/config/mcp_config.json` is written by the Data Agent Kit install** (its
  servers run `googlecloudtools.datacloud-*/mcp_servers/cli/mcp_proxy_bundle.js`). Dismiss it in
  `audit-ignored-config`; never track it.
- **2026-10-25 the 20 skills flagged in Codex but advertised in OMP/Claude stay advertised** (user
  decision). Five have measured OMP model reads (resolve-review-feedback 87, git-worktree 14,
  backlog-batch-delivery 8, git-push 7, gha-log-reader 6), and `00c94b9` already hid the
  explicit-only set.
- **2026-11-08 `[projects."…"]` tables in `.codex/config.toml` naming paths missing on this
  host belong to another machine**: never delete them. `mask-codex-state.sh` keeps each
  `trust_level` per machine, so the committed blob holds the headers and no grants.
- **2026-11-08 Antigravity hands a ness `prompt` to its native approval flow by design** (`~/dev/rust/ness/src/hook.rs` `run_antigravity`), and the Claude and Codex hooks emit nothing for `prompt`, deferring to their permission rules. None is a guard gap. pi confirms through `ctx.ui.confirm` and blocks without a UI (`cb6ccde`, 2026-11-25).
- **2026-11-08 `~/.config/opencode/service.json` is an app-written credential file** (one
  `password` key), untracked via `.gitignore:218`. The `$HOME` scan lists it under
  credential-bearing config: dismiss it, never track it.
- **2026-11-08 OMP `yield` errors (47/121, subagents) stopped 2026-10-12**, and no new
  unknown-tool misses appeared after 2026-10-25.
- **2026-11-15 OMP `bashInterceptor` is disabled.** A label-only probe (14d, 430 files) found 498 of
  771 bash errors were interceptor blocks, and 487 of those were compound commands where one
  fragment matched a default rule, so the named tool could not replace the command. The scanner now
  labels these `interceptor`; a non-zero OMP `interceptor` count means the setting was re-enabled.
- **2026-11-25 OMP `skills.ignoredSkills: [codex/*]` is live, not dead config.** `75fa5a5` added it
  because OMP started in `~` loads `~/.codex/skills` as `codex/<name>` aliases (34 measured then).
  `~/.codex/skills` still holds `exa-search` and `.system`.
- **2026-11-25 the Antigravity guard matcher `"*"` is deliberate.** `run_antigravity` in `~/dev/rust/ness/src/hook.rs` ignores the tool name and reads `CommandLine`/`TargetFile`/`CodeContent`/`ReplacementContent`/`ReplacementChunks` plus `manage_task` `send_input`. The corpus covers `run_command`, `write_to_file`, `replace_file_content`, `multi_replace_file_content`, and `manage_task`, but agy's full tool set is undocumented, so a name list could miss a writer.
- **2026-11-25 long `graphify`/`paseo-plugin` descriptions are not worth forking.** Both skills are
  vendored: `just _graphify-sync-skill` re-syncs graphify, and Paseo installs paseo-plugin (captured
  in `ad3a5fa`). OMP advertises compacted descriptions, and Claude (5 files) and Codex (0) were
  nearly idle in the window.
- **2026-11-26 OMP edit `unseen_lines` (206 of 371 edit errors, 3,590 attempts in 30 days) is agent behavior**, the same family as the closed `stale_anchor` item: the model edits lines it has not read. No config lever was found.
- **2026-11-26 the 30-day OMP `interceptor` (504) and `guard` (16) counts are residue.** Both are 0 from 2026-11-16 onward, so `bashInterceptor` and the ness hook are still disabled.
- **2026-11-26 the OMP `sudo` deny does not reach `eval`, by decision.** A `bash.patterns` deny covers the `bash` tool only (`omp://approval-mode.md`); `tools.approval.eval: prompt` would reject in headless subagents. Flag only a change to `approvalMode`.
- **2026-11-26 generated Claude commands stay model-invocable.** `.claude/CLAUDE.md` relies on `/git:commit`; the duplicate slash entries beside manual-only skills are accepted.
- **2026-11-26 Pi `sessionDir` stays pinned to the default root.** Removing it changes the on-disk layout and orphans existing sessions for `--resume`; the cost is negligible at 19 session files.
- **2026-11-26 two pending patches against the same hunk cannot both apply.** Check `git apply --check` for each patch in sequence, in a scratch copy, before reporting a patch set as pending.
- **2026-11-26 a V1-shaped opencode plugin is not proven loaded by `opencode debug config`**, which exits 0 without loading plugins. Proof is a blocked call in a live session, or the plugin-load lines in opencode's own log.
- **2026-11-26 `git-commit` and `gh-stack` are model-invocable by decision.** Their `agents/openai.yaml` flags were removed (`fix(skills): Let Codex see git-commit`, `fix(skills): Correct Codex rename artefacts`) because `.codex/AGENTS.md` tells the model to use `git-commit` and `gh-stack` is a trigger-based ability. The generator derives the Claude wrapper from the same sidecar. Do not re-flag either as a missing procedural flag; the `gh-stack`/`git-stack` submit conflict was resolved by a local override in `.agents/skills/gh-stack/SKILL.md` forbidding `gh stack submit` (`docs/decisions/2026-12-08-reconcile-gh-stack-and-git-stack-submit-guidance.md`).
- **2026-11-26 bats tests that run a hook must isolate the flywheel ledger.** A hook test without `XDG_STATE_HOME` set to a temp dir appends fake scaffold firings to `~/.local/state/flywheel/dotfiles/scaffolds.jsonl`; 35 such `claude-pre-commit-format` records were written on 2026-11-26. Discount a same-day burst of that scaffold before treating it as hook usage.

- **2026-12-24 Pi reported zero usage because every session failed, not because the scanner missed events.** All four sessions since 2026-12-08 hold only errored assistant turns (`stopReason: error`, empty content): the default `gpt-5.6-sol` is rejected for a ChatGPT-account Codex login. `scan_pi` now emits `turn_abort` `stop_error` (never `errorMessage`). There is no Pi MCP mapping to add because Pi has no MCP servers configured. Models that pass on this account: `gpt-6-luna`, `gpt-5.6-luna`, `gpt-5.6-terra`.
- **2026-12-24 `.gemini/antigravity-cli/settings.json` is copy-class (`home_spec.py` `COPY_CLASS`), not a symlink.** Repo-only edits never deploy and `home-capture` lets the live file win. `agy-plugins.py check` now reports live/repo drift outside `trustedWorkspaces`.
- **2026-12-24 `~/.omp/agent/config.json` is cmux's `cmux-tui-journal-plugin`**, recreated after deletion and read by nothing in OMP. `audit-ignored-config.py` classifies it as state by its first-line marker; `config.json` is deliberately not in `STATE_NAMES`.
- **2026-12-24 `release` stays model-invocable.** Publishing runs through CI `just release`, so the ability is accepted.
- **2026-12-24 Pi prompt/skill name duplicates are accepted**, as for Claude on 2026-11-26.
- **2026-12-24 the Codex `@openai-curated-remote` plugins are real**, hidden only while `codex login status` reports "Not logged in". The 12 `claude-plugins-official` plugins, `pup@datadog-pup`, and both marketplaces were removed.
- **2026-12-24 Antigravity keeps `always-proceed`/TURBO with ness as the only gate** ([decision](../../../../docs/decisions/2026-12-24-accept-ness-as-the-only-antigravity-gate.md)). The inert `permissions.allow` list was deleted.
- **2026-12-24 OMP `speechgen` disabled, `computer` kept**, by decision.
- **2026-12-24 L10/L11 hook-count measurement is pending `codex login`.** Until Codex is logged in, `codex exec` cannot run, so the doubled-hooks question in `docs/decisions/2026-12-16-relocate-codex-source-root.md` stays unmeasured.
- **2026-12-24 `edit.modelVariants` needs no new entries.** OMP 14-day edit grammar errors: `claude-opus` 0 of 149, `claude-fable` 0 of 147, covered `claude-sonnet`/`haiku` 2 of 429 attempts; the threshold (2x the covered rate and at least 10 errors) is not met.
- **2026-12-24 `opencode plugin list --standalone` loads no plugins** ("No plugins found"), so it cannot replace the background-service probe. The flapping `unavailable` result was the 5 s probe timeout; opencode now gets 20 s.
- **2026-12-24 Claude's `Bash(<cmd> :*)` syntax is reserved.** `Bash(git push * :*)` is read as a literal prefix and never matches; `:**` matches as a wildcard but prints a lint warning at startup.
