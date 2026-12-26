---
name: review-loop
description: Use when invoked as `$review-loop` or asked to repeat the review, post, resolve, and CI-fix cycle on a pull request until a round limit or until no finding at or above a severity remains. Pushes commits and posts review comments; not for a single read-only review (review-pr).
license: MIT
compatibility: Requires GitHub CLI (gh) and a harness that can spawn subagents
---

# Review Loop

Repeat review → post findings → resolve → fix CI on one pull request, in this session, until a round limit or until no blocking finding remains. The sub-skills own their own procedures; this skill owns the loop, the stop rules, and the hand-offs between them.

## Arguments

- PR reference: URL, `owner/repo#N`, `#N`, or omitted (the current branch's PR).
- `--max-rounds N`: integer ≥ 1, default 3.
- `--until high|medium|low`: default `low`. A finding is *blocking* when its severity is at or above this level.

## Preflight

Resolve the PR to a URL, then run `gh pr view <url> --json headRefName,headRefOid,isCrossRepository,state,assignees` and `gh api user --jq .login`. Stop without doing anything else, in this order, when (stops 1-3 and the `origin` check below happen before any fetch, worktree, comment, or push; stops 4-5 run against the bound worktree after the fetch and any worktree creation):

1. `state` is not `OPEN`.
2. The authenticated login is not among `assignees[].login` (case-insensitive). Print exactly: `review-loop only runs on pull requests assigned to you (<login>); <url> is assigned to <logins, comma-separated, or "no one">. Use review-pr for a read-only review.` Never offer to assign the user: assignment is ownership, the loop modifies only pull requests the user owns, and a read-only review of someone else's PR is `review-pr`. The launcher makes the same check; repeat it here because the skill can be invoked without the launcher. The check runs once; a later change of assignee does not interrupt a running loop.
3. `isCrossRepository` is true (the loop cannot push to a fork).

Next, confirm the current repo is the PR's repository: run `gh repo view --json nameWithOwner -q .nameWithOwner` in cwd and compare it case-insensitively with the PR's `<owner>/<repo>`; stop if it differs or the command fails (cwd is not a git repo, or has no resolvable GitHub remote). Then bind `worktree` on `headRefName`:

- If `git branch --show-current` is already `headRefName`, use cwd as `worktree`.
- Otherwise, run `git fetch origin +refs/heads/<headRefName>:refs/remotes/origin/<headRefName>`.
  - First check `git worktree list --porcelain` for an entry with `branch refs/heads/<headRefName>`, ignoring entries marked `prunable` or whose path no longer exists (run `git worktree prune` first so a stale entry cannot block `wt switch`). If `headRefName` is already checked out in another worktree, switch to that existing worktree by binding its path as `worktree` (do not run `git switch`, which fails when a branch is checked out elsewhere).
  - Otherwise, if `wt` is on `PATH`, create the local tracking branch when absent (`git show-ref --verify --quiet refs/heads/<headRefName> || git branch --track <headRefName> origin/<headRefName>`) and bind an isolated worktree via `~/.agents/skills/git-worktree/SKILL.md`: `worktree=$(wt switch <headRefName>)`. Prefer a worktree over switching cwd, because another session may be using the current checkout.
  - Otherwise (`wt` is not on `PATH` and `headRefName` is not checked out in another worktree), stop if cwd's `git status --porcelain` is non-empty; otherwise create the local tracking branch when absent (`git show-ref --verify --quiet refs/heads/<headRefName> || git branch --track <headRefName> origin/<headRefName>`), run `git switch <headRefName>`, and use cwd as `worktree`.
  - Whenever `<worktree>` differs from cwd, follow the `git-worktree` session rebase protocol: run all git, file, and sub-skill operations inside `<worktree>` with absolute paths.

Then verify `<worktree>`, stopping in this order when:

4. `git -C <worktree> status --porcelain` is non-empty.
5. `git -C <worktree> rev-parse HEAD` differs from `headRefOid`. Run `git -C <worktree> fetch origin +refs/heads/<headRefName>:refs/remotes/origin/<headRefName>` and try `git -C <worktree> merge --ff-only <headRefOid>`; if that succeeds, report it explicitly (`Fast-forwarded <worktree> from <old sha> to <new sha>`), including when `<worktree>` is the user's own checkout; if it fails or `HEAD` still differs from `headRefOid` (ahead or diverged), stop. The reviewer reads GitHub's head while fixes are made and pushed from `<worktree>`, so a checkout that is ahead or diverged must be reconciled first.

When stop 4 or 5 fires and Preflight created `<worktree>` itself, remove it with `git worktree remove <worktree>` (it is clean, since nothing ran in it beyond the fast-forward attempt); when Preflight reused an existing worktree or cwd, leave it untouched. In either case report the worktree path in the stop message.

## Each round

For `r` = 1…N, record `head_before = git -C <worktree> rev-parse HEAD`, then:

1. **Review.** Spawn one fresh subagent (OMP: `task` with `agent: "reviewer"`; other hosts: the default subagent). Its prompt: read and follow `~/.agents/skills/review-pr/SKILL.md` with `run inline`, `review-only: do not edit files, commit, push, or post GitHub comments`, the PR URL, `<worktree>` as the repository working directory when `<worktree>` differs from cwd, nothing else from this conversation, and "end your report with one fenced `json` block in exactly this shape":

   ```json
   {"base_sha": "", "head_sha": "", "verdict": "approve|approve-with-comments|request-changes",
    "counts": {"high": 0, "medium": 0, "low": 0},
    "suppressed": {"high": 0, "medium": 0, "low": 0},
    "findings": [{"n": 1, "severity": "high|medium|low", "path": "", "start_line": 0, "end_line": 0, "description": "", "fix": ""}]}
   ```

   Parse the last fenced `json` block. If it is missing or unparsable, spawn the review once more; a second failure stops with `review-failed`. Decide only from this object, never from the prose.
2. **Clean or deferred?** `suppressed` counts findings the review withheld because they overlap an unresolved thread. A *blocking suppressed* finding is one in `suppressed` at or above the threshold. If there is no blocking finding and no blocking suppressed finding → stop with `clean`. If there is no blocking finding but there is a blocking suppressed finding → stop with `deferred`: the remaining work sits in unresolved threads (typically ones left open by the no-ask policy) that need the user, so another round would change nothing. Sub-threshold findings of a stopping round are listed in the final report only; in any other round step 4 posts every finding.
3. **Stuck?** A finding repeats when the previous round had a finding on the same `path` whose line range is within 5 lines. Any blocking finding that repeats → stop with `stuck`, before posting.
4. **Post.** Write every finding of the round as `N. **<Severity>** — <description> Suggested fix: <fix>` followed by `https://github.com/<owner>/<repo>/blob/<head_sha>/<path>#L<start_line>-L<end_line>`, then follow `~/.agents/skills/pr-post-review-findings/SKILL.md` for all of them.
5. **Resolve.** Follow `~/.agents/skills/resolve-review-feedback/SKILL.md` in its all-comments flow for the PR URL.
6. **CI.** Follow `~/.agents/skills/ci-fix/SKILL.md` for the PR URL. No checks configured counts as green. Any `ci-fix` stop other than all required checks passing → stop with `ci-blocked`.
7. **Progress?** `git -C <worktree> rev-parse HEAD` equals `head_before` → stop with `no-progress`.

After round N completes, stop with `max-rounds` and say that the last round's fixes were not re-reviewed.

## No-ask policy

Inside the loop, where a sub-skill says to ask the user (an ambiguous or unverifiable comment in `resolve-review-feedback`; a fix that would need a check suppressed in `ci-fix`), do not ask and do not guess: reply on the thread saying what is unclear, leave it unresolved, and record it as deferred. Never suppress a check.

## Finish

For every stop reason reached after at least one push, follow `~/.agents/skills/pr-update-desc/SKILL.md`. Then report:

```text
Review loop: <owner>/<repo>#<n> — stopped: <clean|deferred|max-rounds|stuck|no-progress|ci-blocked|review-failed> after <r> round(s)
| Round | Head | High | Medium | Low | Posted | Resolved | Deferred | CI |
Open: <each unresolved or deferred finding: path:line — description>
Worktree: <worktree>   (only when Preflight bound a worktree other than cwd; verbatim, so the binding survives compaction)
<pr url>
```

If no `reviewer` agent kind exists and the default subagent was used, add `--review-model had no effect` to the report.

## Limits

On OMP the `reviewer` subagent cannot fan out further at the default nesting depth, so a large PR gets a single-pass review each round; `review-pr` from a top-level session remains the deeper review.
