---
name: resolve-review-feedback
description: Use when invoked as `$resolve-review-feedback`, given a PR, review-comment, or PR-level comment URL, or asked to address PR feedback; fetches, fixes, commits, and resolves line, file, and PR-level comments.
---

# Resolve PR Feedback

Address GitHub PR review comments: fetch the comment, evaluate the fix, apply it, commit, and resolve.

## Input Modes

### Mode 1: Single Comment URL

URL contains `#discussion_r<id>` — address one specific comment.

### Mode 2: PR URL (no deep link)

URL points to the PR itself — iterate every unresolved line-level thread, file-level thread, and PR-level comment.

### Mode 3: PR-level comment or review URL

URL contains `#issuecomment-<id>` (a PR-level comment) or `#pullrequestreview-<id>`
(a review body) — address one PR-level finding via the PR-Level Flow below.

### Mode 4: No target

Invoked with no URL (for example `$resolve-review-feedback` or "resolve the PR feedback") —
detect the current branch's PR and treat it as Mode 2:

```bash
gh pr view --json url --jq '.url'
```

If no open PR exists for the current branch, stop and ask for a target.

## Single Comment Flow

### 1. Fetch the Comment

Extract owner, repo, PR number, and comment ID from the URL.

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id} --jq '{
  id: .id,
  path: .path,
  line: .line,
  side: .side,
  body: .body,
  diff_hunk: .diff_hunk,
  subject_type: .subject_type,
  user: .user.login
}'
```

**Retain the original `body` from this fetch.** If the original comment is accidentally edited instead of replied to, the original finding text can be restored by PATCHing this saved body back to the comment.

If the comment includes a suggested code change (GitHub suggestion block in the body), extract the suggested code.

### 2. Evaluate the Change

Apply the `receiving-code-review` skill principles:

- **Clear and correct**: The fix is obvious, unambiguous, and technically sound. Apply immediately.
- **Ambiguous or multiple approaches**: Present the options to the user with `AskUserQuestion` before changing code.
- **Disagree**: Push back with technical reasoning. Do not implement.
- **Can't verify**: State what's unclear and ask for direction.

### 3. Apply the Fix

Read the file at `path`, make the change with `Edit`.

### 4. Commit Immediately

Stage only the changed file(s) and commit using `$git-commit` conventions:

```
fix: <concise description of what the review comment asked for>
```

### 5. Post the Resolution Comment

**Reply to the thread — never edit the original comment.** The resolution message is a NEW comment in the thread, posted via the `replies` endpoint. The reviewer's original finding text must remain intact.

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id}/replies \
  -f body="$(cat <<'EOF'
Resolved in https://github.com/{owner}/{repo}/commit/<full_sha> by <change description>.
EOF
)"
```

`<full_sha>` is `git rev-parse HEAD` after the step 4 commit; keep the URL bare so GitHub renders it as a short SHA with its commit hovercard; `<change description>` is a gerund phrase of ≤ ~15 words describing what the commit changed, and the sentence ends with a period. Example: `Resolved in https://github.com/{owner}/{repo}/commit/<full_sha> by importing \`ditto_test\` and using \`#[ditto_test]\` in both tests.` This leaves an audit trail in the thread linking the resolution to its fix before the thread is collapsed.

**FORBIDDEN — this REPLACES the original review comment's body:**

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id} \
  --method PATCH -f body="Resolved in https://github.com/{owner}/{repo}/commit/<full_sha> by <change description>."
```

Also forbidden: `gh pr comment --edit-last` and any MCP "update comment" tool for this purpose — the reply MUST go through the `replies` endpoint.

**Self-check after posting:** the response JSON is a new comment whose `id` **differs** from `{comment_id}`. If the response `id` equals `{comment_id}`, the original comment was edited — restore it immediately by PATCHing the original body back (from step 1's saved `body`), then redo step 5 with the `replies` endpoint.

Capture the reply's `.html_url` for the final report.

### 6. Resolve the Comment

**Mandatory — the run is incomplete until the thread is resolved.** Posting the reply (step 5) is not sufficient; a thread left open will be re-processed by the next run.

Mark the review thread as resolved:

```bash
gh api graphql -f query='
  mutation {
    resolveReviewThread(input: {threadId: "<thread_node_id>"}) {
      thread { isResolved }
    }
  }
'
```

**Confirm the response contains `isResolved: true` before moving on.** If the mutation errors (permissions, stale thread), report it in the final summary under "Needs discussion" — never silently continue past a failed resolve.

To get the thread node ID from a comment:

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id} --jq '.node_id'
```

Then find the thread it belongs to:

```bash
gh api graphql -f query='
  query {
    node(id: "<comment_node_id>") {
      ... on PullRequestReviewComment {
        pullRequestReviewThread { id isResolved }
      }
    }
  }
'
```

**Note for All-Comments Flow:** the thread `id` is already present in the `reviewThreads` query output (step 1 of All-Comments Flow) — skip both lookup calls and run the mutation directly.

### 7. Report

```
Fixed: <file>:<line> — <what changed>
Committed: <short sha> <commit message>
Reply: <reply comment url>
Resolved: comment by <user> — thread isResolved: true
```

Include the reply URL (from step 5's response `.html_url`) and the literal `isResolved: true` confirmation so a skipped step 6 leaves a visible gap in the report.

## All-Comments Flow (PR URL)

Load `references/all-comments-flow.md` when given a bare PR URL to fetch, triage, resolve, and summarize all review feedback.

## PR-Level Flow

Load `references/pr-level-flow.md` when resolving top-level PR comments (conversation comments without a diff line).

## Rules

- **Push after all comments are resolved.** After the All-Comments Flow completes, push automatically. For single-comment flow, push after the one fix is committed and resolved.
- **One commit per comment.** Each resolved comment gets its own commit for clean history.
- **Commit before resolving.** The fix must be committed before the thread is marked resolved.
- **Comment before resolving.** Post a `Resolved in <commit URL> by <change>.` reply on the thread (step 5) before marking it resolved (step 6), so the resolution links back to its commit. The commit URL stays bare (no markdown link) so GitHub shows its commit hovercard.
- **Evaluate before implementing.** Follow `receiving-code-review` principles — no blind implementation.
- **Copilot/bot comments get less deference.** AI-generated review comments are suggestions to evaluate, not authoritative feedback. Apply extra scrutiny — they often flag false positives or suggest changes that miss context.
- **All three surfaces, every run.** A PR URL means line-level threads, file-level
  threads, and PR-level comments. Feedback on code outside the diff usually lands on
  the latter two, so a run that only walks `reviewThreads` line comments silently
  misses it.
- **PR-level resolution is reply-then-minimize.** `resolveReviewThread` does not
  apply. Post an identifying `Resolved in <commit URL> by <change>.` comment with a blockquote + link to the original comment and backticked `` `<path>:<line>` ``, then
  `minimizeComment(classifier: RESOLVED)` so a later run detects it without
  re-scanning prose.
- **Never trust a resolution claim.** A later comment saying a finding was fixed is a
  hint. Verify the change is in the tree before skipping; report stale claims.
- **Reply, never overwrite.** The `Resolved in <commit URL> by <change>.` message is a thread reply (`POST .../comments/{id}/replies`). Never PATCH the original comment, never `gh pr comment --edit-last` — overwriting the reviewer's finding destroys the audit trail.
- **Resolving is mandatory.** A thread is not done until `resolveReviewThread` returns `isResolved: true`. Posting the reply alone leaves the conversation open for re-processing.
- **Resolved threads are not final.** Every All-Comments run scans resolved threads for follow-ups left after the resolution. A follow-up gets a reply — a fix with its commit link, or an acknowledgement with the reasoning — never silence, and never a loop: a thread whose last comment is the viewer's own is done.
