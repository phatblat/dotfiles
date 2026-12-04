---
alwaysApply: false
paths: .config/git/**, .gitignore
---

# Git Workflow Conventions

## Commits

- Conventional commits: `feat:`, `fix:`, `docs:`, `chore:` (imperative mood, present tense)
- GPG signing enabled globally
- Never bypass hooks with `--no-verify`

## Branches

- Feature branches: `ben/<topic>` or daily weekday names
- Every new branch MUST have remote tracking set up immediately after creation:
  ```bash
  git push -u <remote> <branch>:<branch>
  ```
- Verify with `git branch -vv`. Never let tracking point to the source branch.
- `main` is protected — cannot push directly

## Worktrees

- Location: `~/.worktrees/<path-key>/<branch>` ONLY
- `<path-key>` = repo root relative to `~` with `/` replaced by `-`
- **Dotfiles repo:** Checked out at `~/dev/dotfiles` (deployed to `$HOME` via `mise dot` symlinks); worktrees live under `~/.worktrees/dotfiles/<branch>` like any other repo
- Before moving a local branch ref, check `git worktree list --porcelain` if that branch may be checked out elsewhere
- Never run `git fetch <remote> <branch>:<branch>` for a branch that could be active in another worktree
- Fetch remote-tracking refs only (`git fetch origin --prune`) and rebase/merge against `origin/<branch>`
- After merging/closing a PR: `git worktree remove <worktree-path>`
- Never force push to main/master

## PRs

- Follow the `pr-style` skill for title, body, labels, assignment, and draft policy

## Git Config Structure

- Global: `~/.config/git/config` (tracked; `~/.gitconfig` must not exist — it would override identity)
- Work identity: `~/.gitconfig-ditto`, pulled in by `includeIf "gitdir:~/dev/_GETDITTO/"`
- Rerere enabled

## .gitignore

- Uses negation-aware sorted ordering — after editing, run `just format` (checked by `just lint`; hk's `gitignore-sort` step)
