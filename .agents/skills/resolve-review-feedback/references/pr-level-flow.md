# Resolve Review Feedback: PR-Level Flow

## PR-Level Flow

PR-level feedback lives on two surfaces, neither threaded, so `resolveReviewThread`
does not apply to either.

Fetch both in one call:

```bash
gh api graphql -f query='
  query {
    repository(owner: "{owner}", name: "{repo}") {
      pullRequest(number: {pr}) {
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

Every `comments` node is a candidate finding. A `reviews` node is a candidate only
when `body` is non-empty — a review with an empty body is just the envelope around
inline comments already covered by the thread flow.

Single-target fetches for Mode 3:

```bash
gh api repos/{owner}/{repo}/issues/comments/{comment_id}   # #issuecomment-<id>,  node_id starts IC_
gh api repos/{owner}/{repo}/pulls/{pr}/reviews/{review_id} # #pullrequestreview-<id>, node_id starts PRR_
```

Document the resolution-detection ladder, in order, stopping at the first hit:

1. **Minimize marker.** `isMinimized: true` means already handled — this skill sets
   it in step 4 below. Skip the finding and carry `minimizedReason` into the report.
2. **Later-comment scan.** PR-level findings carry no thread state, so scan every
   comment and non-empty review body with `createdAt` strictly greater than the
   finding's for a claim that resolves or defers it. A body counts as a claim when it
   references the finding **and** carries a resolution or deferral signal:
   - references the finding: the file path from the finding's locator footer (basename
     match is enough), the finding's own comment URL or `#issuecomment-<id>` anchor, or
     a distinctive symbol name quoted in the finding.
   - resolution signal: a 7–40 character hex SHA or a `#<number>` reference together
     with any of `resolved`, `fixed`, `addressed`, `landed`, `implemented`.
   - deferral signal: any of `deferred`, `won't fix`, `wontfix`, `out of scope`,
     `tracked in`, `follow-up`.
3. **Verify or accept the claim.** A resolution claim is a hint, not proof — confirm the
   described change is actually present in the working tree before skipping the finding.
   If absent, treat the finding as unresolved and note the stale claim. A deferral claim
   by definition has no tree change — accept it (optionally checking a referenced
   `#<number>` tracker exists) and report it under Skipped instead of reprocessing.
4. **Otherwise** the finding is unresolved — process it through the Single Comment
   Flow steps 2–4 (evaluate, fix, commit), then mark it handled as below.

Locator footer: review tooling that reposts an out-of-diff finding at PR level
appends a footer naming the original location, in either of these forms (verified on
real comments):

```text
_Originally at: https://github.com/<owner>/<repo>/blob/<sha>/<path>#L82-L88_
_Reviewed against https://github.com/<owner>/<repo>/blob/<sha>/<path>#L214-L215_
```

Parse `<path>` (everything after `blob/<sha>/`) and the `#L<start>[-L<end>]` range to
locate the code. Absent a footer, locate from the body text.

Marking a PR-level finding handled — two calls, in this order, replacing thread
reply + `resolveReviewThread`. The reply follows the step 5 format in `SKILL.md` (bare commit URL, gerund `<change description>` of ≤ ~15 words); the trailing `` `<path>:<line>` `` location is extra and does not count toward that limit:

```bash
# 1. Reply. There is no thread, so the comment must identify which finding it answers.
gh api repos/{owner}/{repo}/issues/{pr}/comments \
  -f body="$(cat <<'EOF'
> <first line or title of the finding> ([original comment](<comment_url>))

Resolved in https://github.com/{owner}/{repo}/commit/<full_sha> by <change description> in `<path>:<line>`.
EOF
)"

# 2. Mark it resolved. subjectId is the GraphQL node id (IC_… or PRR_…), not the databaseId.
gh api graphql -f query='
  mutation {
    minimizeComment(input: {subjectId: "<node_id>", classifier: RESOLVED}) {
      minimizedComment { isMinimized minimizedReason }
    }
  }
'
```

Both `IssueComment` and `PullRequestReview` support `minimizeComment`. If
`viewerCanMinimize` is `false`, post the reply, skip the mutation, and record the
finding as "replied, not minimized" in the report — never fail the run over it.

