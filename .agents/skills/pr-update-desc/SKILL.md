---
name: pr-update-desc
description: "Update the PR description for the current branch"
disable-model-invocation: true
---

# pr-update-desc

Use this skill when the user asks to run the migrated command `pr-update-desc` or invokes `$pr-update-desc`.

## Command Template

# Update PR Description

Regenerate and update the GitHub PR description for the current branch based on all commits in the PR.

## Instructions

### 0. Load PR Style

Read `~/.agents/skills/pr-style/SKILL.md` and apply its formatting conventions.

If the target repo has its own PR template (detected in Step 3), the repo template **replaces** the pr-style default body, while pr-style still governs title format (unless the template's frontmatter specifies one), labels, assignment, and draft policy.

### 1. Gather Context

Run a single combined command:

```bash
remote=$(git remote | head -1)
branch=$(git branch --show-current)
default_branch=$(git symbolic-ref refs/remotes/${remote}/HEAD 2>/dev/null | sed "s|refs/remotes/${remote}/||" || echo "main")
echo "remote=${remote} branch=${branch} default=${default_branch}"
```

### 2. Find the PR

```bash
gh pr view --json number,url,title,body --jq '"\(.number)|\(.title)|\(.url)"'
```

If no PR exists for the current branch, stop and report: "No open PR found for branch `${branch}`."

### 3. Collect Commit History

Get all commits on this branch since it diverged from the default branch:

```bash
git log --oneline ${default_branch}..HEAD
```

Also get the full diff stat for a high-level summary of what changed:

```bash
git diff --stat ${default_branch}...HEAD
```

These outputs are used when filling in the selected PR template (or the pr-style default body if no repo template is found).

#### 3a. Detect the repo's PR template

Follow **Detection** in `~/.agents/skills/pr-style/references/templates.md` (run read-only in parallel with diff inspection; defer selection to Step 4).

### 4. Generate PR Description

#### 4a. Select and apply the template

Follow **Selection Precedence** and **Common Application Rules** in `~/.agents/skills/pr-style/references/templates.md` using the Step 3 log/diff.

`pr-update-desc` frontmatter handling: for an existing PR, `gh pr edit --body` only rewrites the body, so do **not** change the PR title or existing labels based on frontmatter; still record the template source in the report. If labels must be updated, direct the user to `$pr-create`/`gh pr edit` options rather than inventing label edits here.

### 5. Update the PR

```bash
gh pr edit --body "<generated description>"
```

Use a HEREDOC to pass the body to preserve formatting:

```bash
gh pr edit --body "$(cat <<'EOF'
<generated description>
EOF
)"
```

### 6. Report Result

Output:

```
✅ Updated PR #<number> description
<pr_url>
Template: <name or default pr-style body>
```
