# Backlog grooming

The procedure an owner-attended agent session follows to groom `dotfiles`'s backlog. The owner starts it by invoking the `groom-backlog` skill (vendored from `phatblat/conventional-docs`), which only names this file; where any skill and this file differ, this file wins. The decision behind the extended Backlog schema and this runbook is [2026-12-25-adopt-extended-backlog-schema-and-grooming](../decisions/2026-12-25-adopt-extended-backlog-schema-and-grooming.md). Read `AGENTS.md`, then this file to its end, before the first command.

## Rules

- The agent finds facts; the owner decides. Never change an item's priority, existence, size, `After:` or `Decision:` line, or design without the owner's answer in this session. Factual corrections and hygiene fixes (section 2, passes 13 and 14) need no answer and are listed in the pull request.
- Accept or reject a decision record only after the owner approves that specific record and outcome in this session. Silence, a general instruction to proceed, and approval of a revision do not count, and a record revised in the session needs approval of its final text. Change only the `## Status` sentence, in a commit of its own (`decision: accept <id>` or `decision: reject <id>`) that lands in a pull request merged on the owner's word. A plan the owner approves counts only if it names each record and outcome and each record already exists, in its final text, on the branch the plan approves. The parent agent and subagents are never the owner. Edit a proposed or draft record in place only after the owner approves that edit in this session, factual corrections included. Revise an accepted record only by a new proposed record that supersedes it, plus a dated erratum line on the old record (after `## References`, adding `## References` if absent); the body above `## Errata` is never edited.
- Never edit `docs/charter.md`, `docs/roadmap.md` (if present), or `docs/flywheel.md` during a grooming session, except a single broken link repair the owner approves in this session (see the deletion rule). A direction change the owner wants is written under `## Open questions` in the pull request body.
- Never hand-edit generated files (`.agents/harness/**`, `docs/harness/**`, `docs/agent-harnesses.*`, `.omp/profiles/**`, `.config/mise/conf.d/dotfiles.toml`, `.claude/skills/**`) or `[control_plane]` files named in `.config/ness/policy.toml`.
- An item is read-only when it is held (a branch on `origin` or locally ends with its slug) or an open pull request changes its file; review it and report findings, but edit it only when the owner says so in this session.
- Never close a pull request, delete a remote branch, or touch `.env`, credentials, or `~/.local/state/ness/`.
- Deleting an item (stale, merged away, split away) always: `git rm` the file; remove its slug from every other item's `After:` line (continuation lines included; delete a line that becomes empty, and replace the slug with the surviving item's slug when it was merged or split); rewrite every other link to it (`git grep -n '<slug>' -- '*.md'`). A link in an accepted decision cannot be rewritten; never delete the item while an unrepaired link remains. Never delete an item that a read-only dependent (held, or changed by an open pull request) still names in its `After:` line, because that line would then name a missing item and `just backlog` would show `invalid:`. Defer such a deletion and list it under `## Held items`.

## 1. Start

1. Record the UTC date (`YYYY-MM-DD`) and run `git fetch origin`.
2. The branch is `docs/groom-backlog-<YYYY-MM-DD>`. Resume when `origin` already has a `docs/groom-backlog-*` branch with no merged pull request (`git ls-remote --heads origin 'docs/groom-backlog-*'`, then `gh pr list --state merged --head <branch>`), whatever its date: use that branch's name for `<date>` below, check it out via `wt switch <branch>`, read its `TODO.md`, and continue at the first unchecked step. Otherwise create the branch from `origin/main` (or the owner's active base branch when the owner specifies one) and bind its worktree via `wt switch docs/groom-backlog-<date>`. Run every later command in that worktree. Push on the first commit, not before.
3. Read, in order: `docs/charter.md` (goals and route), `docs/tooling-dimensions.md` (parity dimensions), `docs/roadmap.md` (if present), and the last 5 rows of `docs/flywheel.md` (recent agent-harness cycle notes).
4. Snapshot state:

   ```bash
   just backlog
   git ls-remote --heads origin | grep -E -f <(ls docs/backlog | sed -E 's|^(.*)\.md$|/\1$|') || true
   git branch --list --format='%(refname:short)' | grep -E -f <(ls docs/backlog | sed -E 's|^(.*)\.md$|/\1$|') || true
   gh pr list --state open --json number,title,isDraft,headRefName,updatedAt,files
   git log origin/main --merges --grep 'docs/groom-backlog-' -1 --format='%H %ad' --date=short
   ```

   The last command names the previous grooming merge; with none, the "since last grooming" window of pass 11 is the last 30 days. The held-branch commands and the `files` of open pull requests give the read-only set (Rules). If `just backlog` shows any `invalid:` line before the session edits anything, record it as finding `F0` and fix it first with the owner's answer.
5. Write `TODO.md` (Conventional Docs Todo skeleton, `Plan: none`) with one step per pass of section 2, one step "Round 0", and placeholders for later rounds. Commit it alone as `todo: sync` and run `git push -u origin docs/groom-backlog-<date>`.

## 2. Inventory and passes

No owner input. Read every item in `docs/backlog/` whole and every decision its `Decision:` line or body links. Record each item's charter goal / domain (shells, package managers, agent harnesses, safety guard, or `none`) and roadmap theme (if `docs/roadmap.md` exists). Then run each pass over all items. Every finding has an id `F<n>`, the item slug(s), the evidence (`file:line`, commit SHA, pull request number, command output) and a recommended resolution, and becomes one unchecked step in `TODO.md`. The passes, in this order:

1. **Stale.** `git log --diff-filter=A --format=%h -1 -- docs/backlog/<slug>.md` gives when the item was filed; then check `git log --oneline <that>..HEAD -- <every path the item cites>`, `git log HEAD --oneline --grep '<slug>'`, and `gh pr list --state merged --search '<slug>' --json number,title,mergedAt`. Check whether the Outcome is now observably true in the code or docs. Fully true: recommend delete, citing the commit or pull request. Partly true: recommend rewriting Problem and Outcome to the remainder.
2. **Duplicates.** Pairs whose Outcomes overlap, that link the same decision, or that cite the same files for the same purpose. Recommend which slug survives (the one whose title states the outcome) and the merged priority (the higher of the two).
3. **Inconsistencies and risks.** An item contradicting its own decision, another item's Outcome, `docs/charter.md`, `docs/tooling-dimensions.md`, or the generated-vs-hand-authored boundary; or an item that would modify `[control_plane]` files (`.config/ness/policy.toml`, `scripts/agent-harnesses.py`, `scripts/agent_plugins.py`, `scripts/harness_policy.py`, `.config/just/rust.just`), credentials, or `$HOME` deployment safety. Each becomes a grilling branch (section 3) whose questions revise the item's design.
4. **Dependencies.** For each pair where one item consumes what another produces (a script change, schema, probe, config key, or decision), recommend an `After:` entry on the consumer. A pair that only touches the same files without consuming gets a `## Notes` line `Related: [<slug>](<slug>.md) — <why>` instead. Report cycles that `just backlog` flags.
5. **Splits.** An item is a split candidate when it is `L` (or unbounded research/sweep work) and its Outcome has independently shippable parts; when another item's `After:` needs only part of it; when part of it is owner-only (pass 9); or when part needs a decision and part does not. Recommend the pieces (title, priority, size, `After:`, `Decision:`), which piece unblocks which waiting item, and whether the original survives as one piece or is deleted.
6. **Priority.** Recommend changes from charter goals (`docs/charter.md`), roadmap theme order (when `docs/roadmap.md` exists), how many waiting items an item unblocks, and anything the owner says in Round 0.
7. **Priority inversion.** An item whose `After:` names an item of lower priority: `just backlog next` takes by priority, so the dependent waits behind lower work. Recommend raising the predecessor to the dependent's priority. `scripts/backlog.py` does not compare priorities across `After:` lines, so check each pair by hand and report the result as a manual check, not as tooling output.
8. **Size and threshold.** A `Decision: none` item whose change would exceed ~100 lines or change behavior, an interface, or a dependency (`AGENTS.md` / Conventional Docs thresholds) should not bypass a decision; recommend removing `Decision: none`. A size (`S` = 1pt, `M` = 2pt, `L` = 6pt) that disagrees with the item's scope: recommend the adjusted size.
9. **Owner-only work.** An item, or part of one, that needs a human-only action — editing `[control_plane]` files, running `ness policy apply` at a TTY, refreshing expired live provider auth/credentials, verifying live billing/usage logs, or interactive macOS/device approval. Recommend splitting it into an unsized item titled for the owner's action with `## Notes` first line `Owner action: an autonomous run never takes this item; delete it once done.`, named in the `After:` line of the sized agent item (or marking the whole item unsized with that note when there is no separate agent-actionable half).
10. **Queue readiness.** From the summary of `just backlog`: list unsized items that could be sized, sized items lacking a `Decision:` line that could take `Decision: none` or link an existing decision, and proposed decision records awaiting the owner. The session writes no new decision for a `needs decision` item unless the owner asks in section 3.
11. **Unfiled work.** Since the previous grooming merge (or 30 days): the `## Consequences` of decisions added (`git log --diff-filter=A --name-only --format= <since>..HEAD -- docs/decisions`), recent deferred/open follow-ups in `docs/flywheel.md`, the `## Status` of `PLAN.md` on held branches (`git show origin/<branch>:PLAN.md`), and draft pull requests not updated for 14 days. Work with no item is a finding recommending `just backlog new`; each stale draft pull request is a finding asking the owner whether to keep it (the agent never closes it).
12. **Scope fit.** An item outside `docs/charter.md`'s goals (or with roadmap theme `none` when `docs/roadmap.md` exists): recommend deleting it or lowering it to `Low` or `Unprioritized`. A goal-shaped item (an Outcome no single change can make true): recommend deleting it or splitting it into concrete items.
13. **Claim drift** (fix; ask only if scope changes). Every backticked path must exist (`test -e`), every backticked symbol must be found by `git grep -n`, and every linked decision's status must match what the item says. Rewrite the sentence to what the code and history show now. A drift that changes what the item asks for becomes a question.
14. **Hygiene** (fix, no question). Missing `## Problem` or `## Outcome`; an Outcome that is not observable (rewrite it as a checkable statement, and ask if the rewrite changes scope); a broken link; formatting issues.

Commit `TODO.md` (`todo: sync`) after the passes.

## 3. Grilling

The owner decides. Work the findings as a design tree in rounds:

- **Round 0** is always one question: "Since `<previous grooming date | the start of the backlog>`, has anything changed in what matters most — a new urgent concern, a goal finished or abandoned, a deadline?" Recommend "no change" only when nothing in recent decisions or flywheel notes suggests otherwise. Re-run passes 6 and 7 with the answer.
- Order of the frontier across rounds: deletions (stale, scope fit) first, then merges, then splits, then dependencies, then priority and inversion, then size, threshold and readiness, then design revisions from pass 3, then unfiled work. A question whose answer depends on another open question waits for a later round.
- Each round asks the whole current frontier, each question formatted as below and separated by `---`. Ask in chat, or in the harness's structured question tool when it can carry the recommended answer.

  ```text
  ❓ **Q<n>** (F<id>) - **<title>**: <question with the evidence and the options>

  ➡️ <recommended answer and why>
  ```

- Record each answer against its finding in `TODO.md` and commit `todo: sync` after each round.
- A design revision edits the item's Problem, Outcome, or Notes. For a proposed or draft record, also edit the record in place; the owner's answer is the approval. For an accepted record, write a new proposed record (`decision: propose <id>`, its Issue opening `This decision supersedes [<old-id>](./<old-id>.md).`), add the erratum line on the old record, and point the item's `Decision:` line at the new id.
- Grilling ends when the frontier is empty and the owner confirms the list of resolutions read back to them.

## 4. Apply

One commit per resolved finding, in round order, with subject `docs(backlog): <what changed>` (or `decision: revise <id>` for an in-place record edit, `decision: propose <id>` for a new record). Follow `.gitmessage` (imperative capitalized subject <= 50 chars for normal commits; event commits exempt up to 72 chars; wrap commit bodies at 72 chars and name the slugs and evidence). Use `just backlog new "<title>" <priority> [<size>]` to file new or split items, then fill `## Problem` and `## Outcome` and add `After:` and `Decision:` lines. Every deletion follows the deletion rule. After every commit `just backlog` must show no `invalid:` line; mark the step done in `TODO.md`.

## 5. Gates and pull request

```bash
just lint
just typecheck-python
bats tests/python-scripts.bats
just home-spec-check
just backlog
```

Fix and re-run a failing gate; a gate that fails on files the session did not touch is reported in the pull request body, not fixed. Push, then open one pull request titled `docs(backlog): groom the backlog on <YYYY-MM-DD>` with the sections `## Summary` (counts: deleted, merged, split, reprioritized, filed, fixed; sized and ready points before and after), `## Changes` (a table: finding, item(s), resolution, commit), `## Fixes without a question` (passes 13 and 14), `## Held items` (read-only findings not applied), `## Open questions` (direction changes, deferred decisions, stale draft pull requests the owner kept), and `## Evidence` (gate output).

```bash
gh pr create --base main --title "docs(backlog): groom the backlog on <date>" --body-file "$TMPDIR/groom-backlog-<date>-pr.md"
gh pr checks <pr> --watch --fail-fast=false >/dev/null || true
```

## 6. Close

When every required check is green, ask the owner to merge. On "merge": `git rm TODO.md && git commit -m "todo: clear"`, push, `gh pr checks <pr> --watch`, `gh pr merge <pr> --merge`; in the main checkout `git pull --prune --rebase`, `wt remove docs/groom-backlog-<date>`, `git branch -d docs/groom-backlog-<date>`. On anything else leave the pull request open with `TODO.md` committed. End with a short report: what changed, sized/ready counts and points, open questions, and the pull request's state.

## Failure cases

| What happens | What to do |
| --- | --- |
| `just backlog` shows `invalid:` before the session edits anything | Report it as finding F0 and fix it first, with the owner's answer. |
| A deletion would leave a read-only dependent's `After:` line naming a missing item | Defer the deletion and list it under `## Held items`. |
| The owner stops answering mid-round | Commit `TODO.md`, push, and leave the branch for a resume (Start step 2). |
| A `docs/groom-backlog-*` branch exists on `origin` with no merged pull request | Resume it (Start step 2). |
| `gh auth status` fails | Never sign in. Push the branch and stop before the pull request. |
| A gate fails twice on the session's own change | Leave the pull request in draft and report. |
