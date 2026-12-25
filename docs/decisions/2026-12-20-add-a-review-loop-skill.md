# Add a review-loop skill

## Issue

This decision extends [2026-12-08-scripted-omp-review-wave-workflow](./2026-12-08-scripted-omp-review-wave-workflow.md).

The review → post findings → resolve → fix CI cycle on a pull request is run by hand across two sessions (`review-pr`, then `pr-post-review-findings`, `resolve-review-feedback`, and `ci-fix` in a second session) and repeated several times per PR. Each repetition re-types the same hand-off, and nothing bounds it. Separately, `pr-post-review-findings` records every posted comment in the daily note, which duplicates data already collected from session logs.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- Sub-skills `review-pr`, `pr-post-review-findings`, `resolve-review-feedback`, `ci-fix`, and `pr-update-desc` already exist and are not restated here.
- A skill cannot select an arbitrary subagent model from prose. On OMP the `reviewer` agent kind runs on the slow role, which `omp --slow <model>` sets.
- `pr-post-review-findings` needs a finding shape that `review-pr` does not emit, and `resolve-review-feedback` and `ci-fix` stop to ask the user.
- `scripts/review-pr.py` is a hyphenated script and cannot be imported; shared code has to live in an importable module.
- `.config/nushell/autoload/rl.nu` already exists, so the launcher has no short alias.
- The loop pushes commits and resolves threads, so it must only touch pull requests the user owns.

## Argument

Run the loop inside one interactive session, with a fresh `reviewer` subagent per round and a structured tally deciding when to stop. **Chosen.** State passes between stages as conversation, and the fixing stages need the session's push and commit context.

## Architectural Decision

1. The loop is the `review-loop` skill, run in one session. A launcher, `review-loop`, starts that session; the skill can also be invoked directly as `$review-loop`.
2. Each round spawns a fresh `reviewer` subagent (OMP: `task` with `agent: "reviewer"`; other hosts: the default subagent) that follows `review-pr` with `run inline` and `review-only`, receives only the PR URL (plus `<worktree>` as the repository working directory when `<worktree>` differs from cwd), and ends its report with one fenced `json` block holding `base_sha`, `head_sha`, `verdict`, `counts`, `suppressed` (counts by severity of findings withheld for overlapping an unresolved thread), and `findings`. The loop decides only from that object; a missing or unparsable block is retried once, then stops with `review-failed`.
3. Arguments: a PR reference (URL, `owner/repo#N`, `#N`, or omitted for the current branch's PR), `--max-rounds N` (default 3, integer ≥ 1), and `--until high|medium|low` (default `low`). A finding is blocking when its severity is at or above `--until`.
4. Preflight stops, in order, before any fetch, comment, or push, when the PR is not open; the authenticated user is not a current assignee; the PR is cross-repository; or the current repo, as reported by `gh repo view --json nameWithOwner`, does not match the PR's repository case-insensitively. Only those checks carry the no-side-effects guarantee. Preflight then binds a worktree on the PR head (fetching, then reusing cwd when already on the branch, reusing an existing worktree for that branch, creating one via `wt`, or switching cwd if clean when `wt` is absent). The remaining stops run against the bound worktree, after the fetch and any worktree creation: it stops if the bound worktree is dirty, fast-forwards if strictly behind `headRefOid`, and stops if `HEAD` still differs (ahead or diverged).
5. The assignee clause: the loop runs only on a PR where the authenticated user is a current assignee. Assignment is ownership and may be shared. Otherwise it stops and names `review-pr` for a read-only review; it never offers to assign the user. The check runs once, at preflight.
6. Each round: review, stop `clean` if there is no blocking finding and no suppressed finding at or above the threshold, stop `deferred` if there is no blocking finding but a suppressed one at or above the threshold (the work awaits the user in unresolved threads), stop `stuck` if a blocking finding repeats (same path, line range within 5 lines) from the previous round, post all findings via `pr-post-review-findings`, resolve via `resolve-review-feedback`, fix CI via `ci-fix` (stop `ci-blocked` unless all required checks pass), and stop `no-progress` if `HEAD` did not move.
7. The seven stop reasons are `clean`, `deferred`, `max-rounds`, `stuck`, `no-progress`, `ci-blocked`, and `review-failed`. After `max-rounds` the report says the last round's fixes were not re-reviewed.
8. No-ask policy: where a sub-skill would ask the user, the loop does not ask and does not guess. It replies on the thread saying what is unclear, leaves it unresolved, records it as deferred, and never suppresses a check.
9. After any stop that follows at least one push, the loop runs `pr-update-desc`, then prints a final report: a header with the stop reason and round count, a per-round table (head, counts, posted, resolved, deferred, CI), the open findings, and the PR URL.
10. The launcher is `scripts/review-loop.py` with a nushell function `review-loop`. Flags: `--max-rounds`, `--until`, `--model`, `--review-model`, `--thinking` (default `high`), and `--profile`. `--review-model` maps to `omp --slow`. It performs the ownership, state, and fork refusals before cloning or fetching.
11. Worktree rule: if the PR head branch is checked out in a clean worktree, the launcher fast-forwards and reuses it and never removes it; a dirty one is refused. Otherwise it creates a worktree, removes it afterwards only when clean with nothing unpushed, and otherwise reports `Worktree retained`.
12. Shared launcher code moves to `scripts/pr_launcher.py`, imported by both `review-pr.py` and `review-loop.py`. There is no alias.
13. Daily-note recording is removed from `pr-post-review-findings`, `work-start-day`, and `review-pr.py`'s `--add-dir` grant.

## Positions

- **A script driving one `omp -p` process per stage.** Rejected: state passes between stages as conversation, and a per-stage output contract would have to be invented and parsed.
- **Extending `/review-wave`.** Rejected: it is read-only and scoped to the feature-delivery team.
- **Resolving in a subagent too.** Rejected: the resolver needs the session's push and commit context and the user's follow-up.

## References

- [2026-12-08-scripted-omp-review-wave-workflow](./2026-12-08-scripted-omp-review-wave-workflow.md) — the scripted review launcher this builds on.
