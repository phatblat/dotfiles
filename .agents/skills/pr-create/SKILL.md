---
name: pr-create
description: Create or update a GitHub pull request for the current branch. Use when the user invokes `$pr-create`, asks to create/open a PR, or wants the current branch pushed and described as a draft PR.
disable-model-invocation: true
---

# pr-create

Create a GitHub PR for the current branch. If a PR already exists, read `~/.agents/skills/pr-update-desc/SKILL.md` in full and follow it to refresh its description instead.

## Workflow

### 0. Load PR style

Use the `pr-style` skill for title format, body template, labels, assignment, and draft policy. Follow those rules for the PR title, body, and label handling. If the target repo has its own PR template (detected in Step 4), the repo template **replaces** the pr-style default body, while pr-style still governs title format (unless the template's frontmatter specifies one), labels, assignment, and draft policy.

### 1. Gather context

Run:

```bash
remote=$(git remote | head -1)
branch=$(git branch --show-current)
default_branch=$(git symbolic-ref refs/remotes/${remote}/HEAD 2>/dev/null | sed "s|refs/remotes/${remote}/||" || echo "main")
echo "remote=${remote} branch=${branch} default=${default_branch}"
```

If `branch` equals `default_branch`, stop and report:

```text
Cannot create a PR from the default branch (`<default_branch>`).
```

### 2. Check for an existing PR

Run:

```bash
gh pr list --head "${branch}" --state open --json number,url,title --jq '.[0] | "\(.number)|\(.title)|\(.url)"'
```

- If a PR exists, report `PR #<number> already exists`, read `~/.agents/skills/pr-update-desc/SKILL.md` in full and follow it to update the description, then stop.
- If no PR exists, continue.

### 3. Ensure the branch is pushed

Check whether the remote branch exists:

```bash
git ls-remote --heads "${remote}" "${branch}"
```

If no remote branch exists, push with an explicit refspec:

```bash
git push -u "${remote}" "${branch}:${branch}"
```

If the remote branch exists, push the current local branch to it:

```bash
git push "${remote}" "${branch}:${branch}"
```

### 4. Collect PR source material

Get branch commits:

```bash
git log --oneline "${default_branch}..HEAD"
```

Get the high-level diff:

```bash
git diff --stat "${default_branch}...HEAD"
```

These outputs are used when filling in the selected PR template (or the pr-style default body if no repo template is found).

#### 4a. Detect the repo's PR template

Follow **Detection** in `~/.agents/skills/pr-style/references/templates.md` (run read-only in parallel with diff inspection; defer selection to Step 6).

### 5. Detect labels

Map conventional commit prefixes in the branch log using the `pr-style` label table. Validate candidate labels against the repo:

```bash
gh label list --json name --jq '.[].name'
```

Apply only labels that exist. If no valid labels exist, omit label flags.

### 6. Create the draft PR

#### 6a. Select and apply the template

Follow **Selection Precedence** and **Common Application Rules** in `~/.agents/skills/pr-style/references/templates.md` using the Step 4 log/diff.

`pr-create` frontmatter overrides: honor `labels:` by merging those labels into the Step 5 validated-label set (still drop any that fail `gh label list` validation). Honor `title:` as the title format/prefix, overriding the `pr-style` title format for this PR. Ignore other frontmatter keys (`assignees:`, `draft:`, etc.) — `pr-style`'s `--draft --assignee @me` flags remain authoritative.

Create a draft PR assigned to the current GitHub user:

```bash
gh pr create --draft --assignee @me --title "<title>" --body "$(cat <<'EOF'
<generated description>
EOF
)"
```

If valid labels were detected, include them with repeated `--label "<label>"` flags.

### 7. Report result

Output:

```text
Created PR #<number> (draft)
<pr_url>
Labels: <applied labels or none>
Assigned: @me
Template: <name or default pr-style body>
```
