---
name: pr-resolve-review-feedback
description: Address GitHub PR review feedback at line, file, and PR level - fetch, evaluate, fix, commit, and resolve
argument_hint: "<PR-URL or comment-URL>"
---

Before any other action, read `~/.agents/skills/resolve-review-feedback/SKILL.md` in full with your file-read tool and follow it.

Done means every addressed review thread returns `isResolved: true` from `resolveReviewThread`, and every addressed PR-level comment is replied to and, when `viewerCanMinimize` is true, minimized. A reply alone is not done.

Arguments: $ARGUMENTS
