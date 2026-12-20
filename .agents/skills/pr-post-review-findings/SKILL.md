---
name: pr-post-review-findings
description: Use when invoked as `$pr-post-review-findings` or when asked to post review findings to the current PR as inline comments.
disable-model-invocation: true
---

# pr-post-review-findings

Post findings from the most recent review or code-review output in the conversation as inline comments on the current PR.

## Workflow

1. Parse findings from the recent conversation. Expected shape:

   ```text
   N. <description>
   https://github.com/<owner>/<repo>/blob/<full-sha>/<path>#L<start>-L<end>
   ```

   If no findings are available, stop and ask the user to run a review first.

2. If the user provided arguments such as `1,2,4`, keep only those finding numbers. Warn for requested numbers that do not exist.

3. Get PR context:

   ```bash
   gh pr view --json number,headRefOid,url --jq '"\(.number)|\(.headRefOid)|\(.url)"'
   ```

   If no open PR exists, stop and tell the user to run `$pr-create` first.

4. For each finding, extract path and use the last linked line as the comment anchor. Post an inline review comment.

   The harness bash guard scans the **entire** command string, including inline JSON, heredocs, and `printf`/`echo` pipes, and denies words such as `truncate` or `shred` ("Dangerous command pattern detected") even when they appear only in review prose. Never put the comment body in the shell command. Write the JSON payload to a temp file with your file-write tool (not `echo`, `printf`, or a heredoc), for example `${TMPDIR:-/tmp}/pr-<pr_number>-finding-<n>.json`:

   ```json
   {
     "body": "<description, JSON-escaped>",
     "commit_id": "<headRefOid>",
     "path": "<path>",
     "line": <line>,
     "side": "RIGHT"
   }
   ```

   Then post it and capture the created comment URL:

   ```bash
   payload="${TMPDIR:-/tmp}/pr-<pr_number>-finding-<n>.json"
   resp=$(gh api repos/{owner}/{repo}/pulls/<pr_number>/comments \
     --method POST \
     --input "$payload")
   comment_url=$(printf '%s' "$resp" | jq -r '.html_url')
   rm -f "$payload"
   ```

   Record `{number, description, path, line, comment_url, kind}` for every posted finding. Use `kind=inline` for successful inline comments.

5. If inline posting fails because the line is not in the diff, fall back to a general PR comment. Write the text (`<description>`, a blank line, `_Originally at: <url>_`) to a temp file the same way as step 4, then:

   ```bash
   fallback_body="${TMPDIR:-/tmp}/pr-<pr_number>-finding-<n>-fallback.md"
   gh pr comment <pr_number> --body-file "$fallback_body"
   rm -f "$fallback_body"
   ```

   Capture the fallback comment URL when possible. If `gh pr comment` prints only a success line, query recent PR comments or use the PR URL as a last-resort link. Record `kind=general`.

6. Report posted and fallback comments with PR URL:

   ```text
   Posted N finding(s) to PR #<pr_number>:
     ✅ #1 — <brief description> (inline at <path>:<line>)
     ⚠️ #2 — <brief description> (general comment — line not in diff)
   <pr_url>
   ```
