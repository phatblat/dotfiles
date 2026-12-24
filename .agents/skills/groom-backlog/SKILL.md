---
name: groom-backlog
description: "Groom this repository's backlog with the owner: merge duplicates, re-prioritize, delete stale items, document dependencies, split items to unblock work, and grill the owner on risks and designs. Runs only when the owner invokes /groom-backlog in a repo that has docs/runbooks/backlog-grooming.md."
license: MIT
disable-model-invocation: true
---

# Groom backlog

This skill is a trigger. It holds no procedure and no state: both live in the repository.

1. Stop unless the owner invoked this skill by name in this turn.
2. Confirm the current repository has `docs/runbooks/backlog-grooming.md`. The repository authors that runbook; this
   skill does not ship one. If it does not exist, stop and say so; do not improvise a procedure.
3. Read the repository's `AGENTS.md`, then `docs/runbooks/backlog-grooming.md`, in full.
4. Follow the runbook exactly, from its first step to its last. Where this skill, any other skill (including
   `grilling`) or your own habits differ from the runbook, the runbook wins.
5. The owner is present: ask the questions the runbook's grilling section names, in its format, and wait for answers.
   Never decide a priority, a deletion, a merge, a split or a design change yourself.
6. End with the short report the runbook's last step asks for.
