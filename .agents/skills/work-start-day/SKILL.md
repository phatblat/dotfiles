---
name: work-start-day
description: Use when invoked as `$work-start-day` or when the user asks to start the work day; covers daily note, yesterday summary, agenda, and daily branch setup.
disable-model-invocation: true
---

# work-start-day

Create or refresh today's daily note, populate yesterday summary and agenda, post daily status comments when appropriate, create meeting sections, and follow `~/.agents/skills/pr-daily/SKILL.md`.

On macOS, run every `linear ...` command outside the sandbox on the first
attempt so the CLI can access credentials stored in the system keychain. Use
scoped escalation with `prefix_rule: ["linear"]`. If a sandboxed command
reports `No keyring entry` or `No API key configured`, retry outside the
sandbox before asking the user to authenticate. Never print, log, or expose
`linear auth token` or an API key.

## Workflow

1. Determine paths:

   ```bash
   today_date=$(date +%Y-%m-%d)
   today_day=$(date +%A)
   today_year=$(date +%Y)
   today_file="${today_date} ${today_day}"
   vault="$HOME/2ndBrain"
   notes_dir="${vault}/daily-notes/${today_year}"
   ```

2. Create today's note if missing from `${vault}/templates/daily-note.md`. Replace Obsidian date placeholders and fix the yesterday link to the most recent earlier daily note.

3. Update startup checks:

   - Query macOS GitHub Actions runner status with `gh api orgs/getditto/actions/runner-groups/8/runners`.
   - Leave [#team-devx](https://dittolive.slack.com/archives/C085N9FK79B) unchecked unless a Slack integration is available.
   - Leave the Casper budget checkbox unchecked (user fills in current spend manually until an API is available).

4. Build the `## Yesterday` section from:

   - Previous daily note.
   - Active Linear tickets from DEVX, DXO, and FORGE:

     ```bash
     for team in DEVX DXO FORGE; do
       linear issue mine --team "$team" --json
     done
     ```
   - GitHub PRs authored or updated by the user since the previous work day.
   - GitHub PRs reviewed by the user since the previous work day.

   Preserve the auto-population comment for reruns.

5. Build today's agenda:

   - Calendar events from available work calendar MCP tools, if configured. Query `ben@ditto.com` and the Engineering Shared calendar (`c_99c6308de217f9bcae7bb2e6e838fa5b4f5eb376b88225af367b8ece07687c7f@group.calendar.google.com`) with `timeZone: "America/New_York"`, merged by start time. Do NOT query `benchatelain@gmail.com`: it only returns free/busy data with no event titles.
   - DEVX/DXO/FORGE tickets in `triage`, `backlog`, or `unstarted` state for the active cycle (query per team with `linear issue mine --team "$team" --json` for `DEVX`, `DXO`, and `FORGE`).
   - In-progress tickets that need daily comments.

   If calendar tools are unavailable, report that and continue with Linear/GitHub sections.

6. Post daily Linear status comments for in-progress tickets that do not already have today's comment by the user. Post via `body_file=$(mktemp)`, write the comment to `"$body_file"`, and run `linear issue comment add <TICKET-ID> --body-file "$body_file"` (remove the temp file afterward).

7. Add or update Work Items sections in today's note using the same format as `$work-track-item`; set `commented:: true` for tickets that received comments.

8. Populate empty meeting sections under `# Meetings` with one H2 per meeting.

9. Read `~/.agents/skills/pr-daily/SKILL.md` in full and follow it to set up the daily branch and draft PR.

10. Report daily note path, previous note, meetings, tickets needing comment, tickets to pick up, branch, and PR.

## Edge cases

- Running twice in one day should be idempotent.
- Monday should use the most recent previous note, normally Friday.
- Missing Linear, GitHub, or calendar auth should be reported without discarding other completed sections.
- If today's note already has a populated Yesterday section, do not overwrite it; refresh agenda and meetings only.
