---
name: wt-move
description: Use when asked to move the current uncommitted work onto a new branch in its own worktree, to "wt-move" or spin the diff out into a new worktree, or when work started on the wrong branch needs isolating. Creates the branch and worktree, moves the diff, and leaves the source clean.
---

# Worktree Move

**Announce at start:** "Using wt-move skill to move the current diff to a new worktree for <branch>."

Creates `<branch>` at the current `HEAD`, creates its worktree with `wt`, and moves the uncommitted diff (staged, unstaged, and untracked) out of the current checkout into it. The source checkout ends clean at the same commit; commits are never moved.

## Inputs

- `<branch>`: the new branch name. If the user gave none, derive a short `<type>/<slug>` from the diff and state it; ask only if the diff has no clear single concern.
- `--allow-home`: pass through to every `wt` call when the repo is the one at `$HOME`. The commands below pass it as `${allow_home:+--allow-home}`, so set `allow_home=1` in that case and leave it unset otherwise.

## Workflow

1. **Preflight** (read-only, from the source checkout):

   ```bash
   src=$(git rev-parse --show-toplevel)
   git -C "$src" status --porcelain=v1
   git -C "$src" branch --list "$branch"; git -C "$src" ls-remote --exit-code --heads origin "$branch"
   wt resolve "$branch" ${allow_home:+--allow-home}
   ```

   Stop and report if: the tree is clean (nothing to move); `<branch>` already exists locally or on the remote, or already has a worktree (`wt resolve` exits 0), since moving a diff onto existing work needs a human decision; a rebase, merge, or cherry-pick is in progress; or the diff contains unmerged paths.

2. **Create the branch and worktree** at the source's `HEAD`, before anything is stashed, so the step most likely to fail runs while the diff is still in place:

   ```bash
   git -C "$src" branch "$branch" HEAD
   wt_path=$(wt create "$branch" ${allow_home:+--allow-home})
   ```

   `wt create` is the only place worktree paths come from; never derive one by hand. It prints only the path on stdout, so the capture is safe. On failure, delete the branch if this step created it and report; nothing else has changed.

3. **Stash the diff**, including untracked files, preserving the staged/unstaged split:

   ```bash
   git -C "$src" stash push --include-untracked -m "wt-move: $branch"
   ```

   Capture the stash ref (`stash@{0}`) and confirm it is the one just made (`git stash list -1`). Stashes are shared by every worktree of the repo, so no patch file is needed. If the stash fails, remove the new worktree with `wt remove "$branch" ${allow_home:+--allow-home}`, delete the branch, and report; the diff is untouched.

4. **Apply the diff in the new worktree**:

   ```bash
   git -C "$wt_path" stash pop --index
   ```

   The branch is at the same commit the stash was taken from, so conflicts are not expected; the realistic exception is an untracked file in the source that is already tracked on the destination. If the pop fails or conflicts, do not drop the stash: it is the only copy. Report the state of both checkouts and the stash ref, and leave recovery to the user.

5. **Verify**: `git -C "$src" status --porcelain=v1` is empty, `git -C "$wt_path" status --porcelain=v1` lists the moved files, and `git stash list` no longer contains the `wt-move` entry.

6. **Bind and hand off.** Follow the git-worktree skill's Session Rebase Protocol from here: use `$wt_path` for every later shell call and file path, and print the one-line harness-specific move command (`/move <wt_path>` for omp). Do not block on the user running it. Restate `$wt_path` in the final report.

## Never

- Never move commits. If the current branch is ahead of its upstream and the user wants those commits moved too, ask: the split (cherry-pick versus reset the source) is a history rewrite the user must choose.
- Never `git checkout` or `git switch` the source checkout; this skill exists so it does not move.
- Never drop or clear a stash that has not been verified as applied.
- Never use `--force` on `wt`, and never commit on the user's behalf unless asked.
- Never reimplement worktree path logic; call `wt`.

## Integration

**Pairs with:** git-worktree (path contract and Session Rebase Protocol), using-git-worktrees (layout), git-commit (committing in the new worktree), branch-finish.
