# Resolve Review Feedback: All-Comments Flow

## All-Comments Flow (PR URL)

### 1. Fetch All Unresolved Comments

```bash
gh api graphql -f query='
  query {
    repository(owner: "{owner}", name: "{repo}") {
      pullRequest(number: {pr}) {
        reviewThreads(first: 100) {
          nodes {
            id
            isResolved
            isOutdated
            subjectType
            path
            line
            comments(first: 10) {
              nodes {
                id
                databaseId
                path
                line
                body
                diffHunk
                author { login }
                createdAt
              }
            }
          }
        }
        comments(last: 100) {
          nodes {
            id
            databaseId
            body
            createdAt
            isMinimized
            minimizedReason
            viewerCanMinimize
            author { login }
            url
          }
        }
        reviews(last: 100) {
          nodes {
            id
            body
            state
            createdAt
            isMinimized
            minimizedReason
            viewerCanMinimize
            author { login }
            url
          }
        }
      }
    }
  }
'
```

Filter to threads where `isResolved` is `false`. Both `subjectType` values are in
scope and handled identically — a `FILE` thread is feedback on the file as a whole
(review comments made outside any diff line) and it resolves through
`resolveReviewThread` exactly like a `LINE` thread.

`line: null` does **not** mean file-level. It means the thread is outdated
(`isOutdated: true`) because the diff moved under it; `subjectType` is still `LINE`.
For those, locate the code by the `path` plus the quoted `diff_hunk` from the
comment body rather than by line number.

### 2. Process Each Thread

For each unresolved thread, apply the Single Comment Flow (steps 2-7).

Each fix gets its own commit. Do NOT batch fixes into one commit — one comment = one commit.

### 3. Check Resolved Threads for Follow-Ups

A resolved thread can receive a new comment after its resolution — a bot re-review, or a reviewer
disputing the fix. Resolving does not stop notifications, and the first-step filter drops these
threads, so scan them explicitly.

Add `viewer { login }` to the step 1 query (a sibling of `repository`) and raise
`comments(first: 10)` to `comments(first: 50)`. For every thread with `isResolved: true`, take its
**last** comment. It is a follow-up when its author is not `viewer.login`. If the last comment is
the viewer's own, the thread is settled — skip it, which is also what stops reply loops.

Evaluate each follow-up per the `receiving-code-review` principles, then reply with
`POST .../pulls/{pr}/comments/{first_comment_id}/replies` (the thread's first comment id; never
PATCH anything). Leave the thread resolved; do not re-open it.

- **Valid and unaddressed** — the problem exists at the current branch head. Fix it, commit
  (one commit per follow-up), and reply `Resolved in <commit URL> by <change>.` in the Single Comment Flow step 5 format.
- **Stale** — the follow-up names a commit (`at <sha>`, "reviewed against <sha>") that is an
  ancestor of the commit that fixed it (`git merge-base --is-ancestor <reviewed> <fix>`), or the
  described problem is absent from the current tree. Reply with an acknowledgement stating which
  commit it reviewed, which commit fixed it, and what the tree now says. Verify before claiming.
- **Incorrect or declined** — reply with an acknowledgement giving the technical reasoning.
- **Unclear or needs a decision** — do not guess; list under "Needs discussion".

Verify the tree before every reply: a claim of "already fixed" without checking the current head
is the same failure as trusting a resolution claim.

### 4. Process PR-Level Findings

After processing all line/file threads, process PR-level comments and reviews via the
PR-Level Flow below.

### 5. Push All Commits

After all threads and PR-level findings are processed, push the branch:

```bash
git push
```

### 6. Summary Report

After processing all threads, follow-ups, and PR-level findings:

```text
## PR Feedback Summary

Line/file threads — resolved: N
  - <path>:<line> [LINE|FILE] — <description> (<sha>)

PR-level comments — resolved: N
  - <path>:<line> — <description> (<sha>) [minimized|replied, not minimized]

Skipped: M
  - <locator> — <reason> (by <user>)

Already handled: K
  - <locator> — <minimize marker | resolution claim in <url>, verified>

Resolved-thread follow-ups — fixed: F, acknowledged: A
  - <path>:<line> — <follow-up summary> → fixed (<sha>) | acknowledged (<reason>) (by <user>)

Needs discussion: P
  - <locator> — <question or options>
```

