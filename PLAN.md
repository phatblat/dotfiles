# Plan: 2026-12-08-track-every-skill-source-in-the-skills-lock-file

> **For agentic workers:** REQUIRED SUB-SKILL: Use subagent-driven-development
> (recommended) or executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every entry under `.agents/skills` is a real directory whose origin is
readable from the tree: personal (no provenance), installed (in
`skills-lock.json`), or forked (`source:` frontmatter plus `## Provenance`).

**Decision:**
[2026-12-08-track-every-skill-source-in-the-skills-lock-file](docs/decisions/2026-12-08-track-every-skill-source-in-the-skills-lock-file.md)

**Architecture:** The `skills` CLI (`npm:skills`, pinned in mise) installs in
project scope from the checkout, writing `.agents/skills/<name>/` and a
version-2 `skills-lock.json` at the repo root. The five out-of-repo symlinks are
replaced by installs from GitHub; the user-scope `.agents/.skill-lock.json` and
its `~/.agents/.skill-lock.json` deployment go away. `generate --check` fails on
any out-of-repo entry instead of skipping it. A `skills` just group wraps
`check`, `update`, and `install --frozen-lockfile`; `skills-check` runs on the
weekly CI schedule, not in `just check`.

**Tech Stack:** `skills` CLI 1.10.1 via mise `npm:` backend, just, bats,
Python (`scripts/agent-harnesses.py`, `scripts/harness_skills.py`,
`scripts/home_spec.py`).

**Probe results this plan relies on (2026-12-09):**

- Project-scope `skills add github/gh-stack --skill gh-stack -y -a codex` in a
  fresh git repo wrote only `.agents/skills/gh-stack/` and `skills-lock.json`
  (version 2, entry has `commit`, `computedHash`, `skillPath`, `source`,
  `sourceType`). No other directory was created: codex's project skill dir *is*
  `.agents/skills`, so `-a codex` is the "no extra agent links" setting.
- `skills check` exits 1 when any entry has an update, 0 otherwise.
- `skills install --frozen-lockfile` reads root `skills-lock.json` version 2
  only; it rejects the version-3 user-scope lock.
- `-a` rejects unknown names and prints the valid list; `codex` is valid.

---

## Task 1: Resolve the overlapping skill pairs

Backlog: [resolve-overlapping-skill-pairs](docs/backlog/resolve-overlapping-skill-pairs.md).
Do this first so a vendored skill that loses its pair is deleted in Task 7
rather than installed.

**Files:**

- Modify or delete, per pair: `.agents/skills/<loser>/`, `.claude/skills/<loser>/`
- Modify: every file `grep -rl '<loser>'` finds outside those two trees
  (`AGENTS.md`, `.agents/harness/commands/git/stack.md`,
  `.agents/harness/commands/pr/resolve-review-feedback.md`,
  `.config/opencode/commands/*.md`, other `.agents/skills/*/SKILL.md`)
- Regenerate: `.agents/harness/generated-paths.json`, `.claude/skills/*`
- Delete: `docs/backlog/resolve-overlapping-skill-pairs.md`

Pairs (vendored / local): `grilling`/`grill-me`, `writing-plans`/`write-plan`,
`executing-plans`/`implement-plan`, `requesting-code-review`/`review-pr`,
`resolve-review-feedback`/`pr-resolve-review-feedback`, `handoff`/`paseo-handoff`,
`gh-stack`/`git-stack`.

For `gh-stack`/`git-stack`: both survive. `gh-stack` is the extension reference
and `git-stack` is the local workflow; the backlog item
`reconcile-gh-stack-and-git-stack-submit-guidance` already handled the
conflicting guidance. Skip this pair.

For each of the other six pairs:

- [ ] **Step 1: Compare**

```bash
for s in <vendored> <local>; do echo "== $s"; sed -n '1,/^---$/p' .agents/skills/$s/SKILL.md | sed '1d'; wc -l .agents/skills/$s/SKILL.md; done
diff <(sed '1,/^---$/d' .agents/skills/<vendored>/SKILL.md) <(sed '1,/^---$/d' .agents/skills/<local>/SKILL.md) | head -80
```

Decide: keep the one whose body is actually followed in practice (the local
rewrite when it exists for a reason stated in its body; otherwise the vendored
one). If both carry content the other lacks, merge into the survivor's body
before deleting. Record the verdict in the commit message.

- [ ] **Step 2: Find references to the loser**

```bash
grep -rnE "\b<loser>\b" --include='*.md' --include='*.toml' --include='*.json' --include='*.py' --include='*.yaml' . | grep -vE '^\./\.(agents|claude)/skills/<loser>/'
```

Rewrite each hit to name the survivor. Do not edit anything under
`.agents/harness/generated-paths.json` or `.claude/skills/` by hand; Step 4
regenerates them.

- [ ] **Step 3: Delete the loser**

```bash
git rm -r .agents/skills/<loser> .claude/skills/<loser>
```

- [ ] **Step 4: Regenerate and verify**

```bash
just harness-generate
python3 scripts/agent-harnesses.py validate
grep -rn "<loser>" .agents .claude .config AGENTS.md | grep -v generated-paths.json ; test $? -eq 1
```

Expected: `validate` exits 0; the grep prints nothing.

- [ ] **Step 5: Commit the pair**

```bash
git add -A -- .agents/skills .claude/skills .agents/harness AGENTS.md .config
git commit -m "refactor(skills): keep <survivor>, drop <loser>" -- .agents/skills .claude/skills .agents/harness AGENTS.md .config
```

After all six:

- [ ] **Step 6: Close the backlog item**

```bash
git rm docs/backlog/resolve-overlapping-skill-pairs.md
git commit -m "chore(backlog): close resolve-overlapping-skill-pairs" -- docs/backlog/resolve-overlapping-skill-pairs.md
```

## Task 2: Pin the skills CLI

**Files:**

- Modify: `.config/mise/config.toml` (the `"npm:…"` block, alphabetical, around line 131-157)

- [ ] **Step 1: Add the pin**

Insert, keeping the block sorted:

```toml
"npm:skills" = "1.10.1"
```

- [ ] **Step 2: Install and verify**

```bash
mise install
mise exec -- skills --help | head -3
```

Expected: `Usage: skills <command> [options]`.

- [ ] **Step 3: Commit**

```bash
git commit -m "deps(mise): pin npm:skills 1.10.1" -- .config/mise/config.toml
```

## Task 3: Move the two existing installs to a project-scope lock

**Files:**

- Create: `skills-lock.json` (repo root, written by the CLI)
- Modify: `.agents/skills/find-skills/`, `.agents/skills/gh-stack/` (rewritten by the CLI)
- Delete: `.agents/.skill-lock.json`
- Modify: `.config/mise/conf.d/dotfiles.toml:42-45` (remove the `~/.agents/.skill-lock.json` entry)
- Regenerate: home spec (`just home-spec`)

- [ ] **Step 1: Re-add both skills in project scope**

Run from the checkout root:

```bash
mise exec -- skills add github/gh-stack --skill gh-stack -a codex -y
mise exec -- skills add vercel-labs/skills --skill find-skills -a codex -y
git status --short
```

Expected: `skills-lock.json` untracked with two entries; the two skill dirs
show modifications (newer upstream content). Review `git diff .agents/skills/`
for anything the repo depended on.

- [ ] **Step 2: Retire the user-scope lock**

```bash
git rm .agents/.skill-lock.json
```

Remove from `.config/mise/conf.d/dotfiles.toml`:

```toml
[dotfiles."~/.agents/.skill-lock.json"]
source = "~/dev/dotfiles/.agents/.skill-lock.json"
mode = "symlink"
relative = false
```

- [ ] **Step 3: Regenerate the home spec and check**

```bash
just home-spec
just home-spec-check
```

Expected: both exit 0.

- [ ] **Step 4: Confirm the CLI reads the new lock**

```bash
mise exec -- skills list
mise exec -- skills check; echo "exit=$?"
```

Expected: `list` names `find-skills` and `gh-stack` as project skills;
`check` reports no updates and exits 0.

- [ ] **Step 5: Commit**

```bash
git add -- skills-lock.json .agents/skills/find-skills .agents/skills/gh-stack
git commit -m "feat(skills): track find-skills and gh-stack in a project-scope skills-lock.json" -- skills-lock.json .agents/skills/find-skills .agents/skills/gh-stack .agents/.skill-lock.json .config/mise/conf.d/dotfiles.toml docs/home-migration.md
```

(Adjust the pathspec to whatever `just home-spec` regenerated; `git status`
shows it.)

## Task 4: Replace the five published-skill symlinks with installs

**Files:**

- Delete (symlinks): `.agents/skills/{authoring-skills,conventional-docs,recording-changes,semantic-versioning,setup-phatblat-skills}`,
  `.claude/skills/{same five}`
- Create (by CLI): the five directories under `.agents/skills/`
- Modify: `skills-lock.json`
- Modify: `scripts/home_spec.py:79-90` (`OUT_OF_REPO` becomes empty)
- Regenerate: `.claude/skills/<five>/SKILL.md` pointers, `antigravity`/`cursor` adapters, `.agents/harness/generated-paths.json`
- Delete: `docs/backlog/make-shared-skill-symlinks-resolve-inside-the-checkout.md`

- [ ] **Step 1: Remove the symlinks**

```bash
for s in authoring-skills conventional-docs recording-changes semantic-versioning setup-phatblat-skills; do
  git rm .agents/skills/$s .claude/skills/$s
done
```

- [ ] **Step 2: Install from GitHub**

```bash
mise exec -- skills add phatblat/skills --skill authoring-skills --skill recording-changes --skill semantic-versioning --skill setup-phatblat-skills -a codex -y
mise exec -- skills add phatblat/conventional-docs --skill conventional-docs -a codex -y
ls -la .agents/skills | grep -c -- '->'
```

Expected: the final count is `0` (no symlinks left). If `--skill` does not
accept repetition, pass `--skill 'authoring-skills,recording-changes,…'` or run
`add` once per skill; the lock result is the same.

- [ ] **Step 3: Drop `OUT_OF_REPO` from the home spec**

In `scripts/home_spec.py`, replace the ten-entry dict with:

```python
OUT_OF_REPO: dict[str, str] = {}
```

Keep `_ANCHORED = … + tuple(OUT_OF_REPO)` as is. Then:

```bash
just home-spec
just home-spec-check
```

- [ ] **Step 4: Regenerate adapters and pointers**

```bash
just harness-generate 2>&1 | grep -c 'skipped (source outside repo)'
python3 scripts/agent-harnesses.py validate
cat .claude/skills/conventional-docs/SKILL.md
```

Expected: grep count `0`; `validate` exits 0; the pointer file carries the
`Generated by scripts/agent-harnesses.py` comment and
`~/.agents/skills/conventional-docs/SKILL.md`.

- [ ] **Step 5: Close the backlog item and commit**

```bash
git rm docs/backlog/make-shared-skill-symlinks-resolve-inside-the-checkout.md
git add -A -- .agents/skills .claude/skills .agents/harness skills-lock.json scripts/home_spec.py
git commit -m "feat(skills): install the five published skills from GitHub instead of symlinking sibling checkouts" -- .agents/skills .claude/skills .agents/harness skills-lock.json scripts/home_spec.py docs/backlog/make-shared-skill-symlinks-resolve-inside-the-checkout.md
```

- [ ] **Step 6: Stop the sibling repos from re-linking**

`just link` in `~/dev/agents/skills` and `~/dev/agents/conventional-docs`
writes symlinks into `~/.agents/skills/<name>`, which `mise dot` now deploys
from this checkout. Do not run those recipes again on this machine. Changing
the recipes themselves is out of scope (Decision clause 7); note it in
`~/dev/agents/skills/ROADMAP.md` only if asked.

## Task 5: Make out-of-repo entries fail `generate --check`

**Files:**

- Modify: `scripts/agent-harnesses.py:223-230` (`command_generate`)
- Modify: `tests/agent-harnesses.bats:170-200`

- [ ] **Step 1: Update the bats test to expect failure**

In the test `agent-harnesses: out-of-repo skills render no adapters and no
drift`, change the two status assertions:

```bash
  [ "$resolving_status" -eq 1 ]
  [ "$dangling_status" -eq 1 ]
  [[ "$resolving_output" == *"out-of-repo skill: ~/.agents/skills/$external_skill -> $target"* ]]
```

and rename the test to
`agent-harnesses: out-of-repo skills fail generate --check and render no adapters`.

- [ ] **Step 2: Run it to see it fail**

```bash
bats tests/agent-harnesses.bats -f 'out-of-repo'
```

Expected: FAIL on the status assertion (exit 0 observed).

- [ ] **Step 3: Implement**

Replace the loop at the top of `command_generate` with:

```python
    _, external_skills = discover_skills(SKILL_SOURCE, ROOT)
    for name, target in sorted(external_skills.items()):
        print(
            f"out-of-repo skill: ~/.agents/skills/{name} -> {target}",
            file=sys.stderr,
        )
    if external_skills:
        print(
            "every .agents/skills entry must live in this repository; install it "
            "with `just skills-update` or `skills add` instead of symlinking "
            "(docs/decisions/2026-12-08-track-every-skill-source-in-the-skills-lock-file.md)",
            file=sys.stderr,
        )
        return 1
```

This fails both `generate` and `generate --check`; a plain `generate` that
silently renders around a symlink would recreate the flapping the 2026-09-11
decision fixed.

- [ ] **Step 4: Run the tests**

```bash
bats tests/agent-harnesses.bats
python3 -m pytest tests/test_harness_skills.py -q
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git commit -m "feat(harness): fail generate on out-of-repo skill entries" -- scripts/agent-harnesses.py tests/agent-harnesses.bats
```

## Task 6: Add the `skills` just group and the scheduled drift check

**Files:**

- Create: `.config/just/skills.just`
- Modify: `justfile:25-37` (add `import '.config/just/skills.just'` in alphabetical order, after `rust.just`)
- Modify: `tests/justfile.bats` (append one test)
- Modify: `.github/workflows/check.yml` (add a schedule-only job)

- [ ] **Step 1: Write the fragment**

```just
# skills — installed-skill provenance via the skills CLI and skills-lock.json

skills := "mise exec -- skills"

# Reports installed skills with a newer upstream commit; exits 1 when any (network)
[group('skills')]
skills-check:
    {{ skills }} check

# Updates installed skills (all, or the named ones) and shows the diff to review before committing
[group('skills')]
skills-update *names:
    {{ skills }} update -p -y {{ names }}
    git -C {{ justfile_directory() }} --no-pager diff --stat -- .agents/skills skills-lock.json

# Restores every installed skill from skills-lock.json without changing it
[group('skills')]
skills-restore:
    {{ skills }} install --frozen-lockfile -a codex
```

- [ ] **Step 2: Import it**

In `justfile`, after `import '.config/just/rust.just'`:

```just
import '.config/just/skills.just'
```

- [ ] **Step 3: Test the recipes exist and `check` stays offline**

Append to `tests/justfile.bats`:

```bash
@test "skills just group: recipes exist and skills-check is not part of check" {
  run just --justfile "$BATS_TEST_DIRNAME/../justfile" --dump --dump-format json
  [ "$status" -eq 0 ]
  dump="$output"
  for r in skills-check skills-update skills-restore; do
    [ "$(jq -r --arg r "$r" '.recipes[$r].attributes | map(select(.group)) | .[0].group' <<<"$dump")" = "skills" ]
  done
  [ "$(jq -r '.recipes.check.dependencies | map(.recipe) | index("skills-check") // "absent"' <<<"$dump")" = "absent" ]
}
```

Run: `bats tests/justfile.bats -f 'skills just group'`. Expected: PASS.

- [ ] **Step 4: Schedule it in CI**

In `.github/workflows/check.yml`, add a job beside the existing ones (match the
file's runner, checkout, and mise setup steps exactly as the `check` job uses
them):

```yaml
  skills-drift:
    if: github.event_name == 'schedule'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      # copy the mise install/setup steps from the `check` job verbatim
      - run: just skills-check
```

The job fails when any installed skill has an upstream update, which is the
signal; it does not update anything.

- [ ] **Step 5: Smoke the recipes**

```bash
just skills-check; echo "exit=$?"
just --dry-run skills-restore
```

Expected: `skills-check` exits 0 (everything was just installed);
`--dry-run` prints the install command.

- [ ] **Step 6: Commit**

```bash
git add -- .config/just/skills.just
git commit -m "feat(just): add skills group for lock-tracked skill installs" -- .config/just/skills.just justfile tests/justfile.bats .github/workflows/check.yml
```

## Task 7: Classify the vendored skills as installed or forked

Vendored today (Decision Issue item 2): `brainstorm`, `writing-plans`,
`executing-plans`, `dispatching-parallel-agents`, `subagent-driven-development`,
`test-driven-development`, `using-git-worktrees`, `requesting-code-review`,
`receiving-code-review` (all `obra/superpowers`), `boris` (blog post),
`gh-stack` and `find-skills` (done in Task 3). Skip any deleted in Task 1.

**Files:**

- Modify or delete per skill: `.agents/skills/<name>/`
- Modify: `skills-lock.json`

- [ ] **Step 1: Fetch upstream for comparison**

```bash
S=/private/tmp/claude-501/s/168201148806/scratchpad/upstream && rm -rf "$S" && mkdir -p "$S" && git -C "$S" init -q
(cd "$S" && mise exec -- skills add obra/superpowers --skill '*' -a codex -y)
ls "$S/.agents/skills"
```

- [ ] **Step 2: Diff each superpowers skill**

```bash
for s in writing-plans executing-plans dispatching-parallel-agents subagent-driven-development test-driven-development using-git-worktrees requesting-code-review receiving-code-review brainstorm; do
  up="$S/.agents/skills/$s"; [ "$s" = brainstorm ] && up="$S/.agents/skills/brainstorming"
  echo "== $s"; diff -rq "$up" ".agents/skills/$s" | head -5
done
```

- [ ] **Step 3a: Identical → installed**

For each skill whose diff is empty:

```bash
git rm -r .agents/skills/<name>
mise exec -- skills add obra/superpowers --skill <name> -a codex -y
```

- [ ] **Step 3b: Different → forked**

For each skill whose diff is not empty, add to its frontmatter (keep `name`
and `description` first):

```yaml
source: https://github.com/obra/superpowers (skills/<name>, <upstream tag or short commit from the lock in $S/skills-lock.json>)
author: Jesse Vincent (upstream author, MIT)
```

and append to the body, before any closing section:

```markdown
## Provenance

Forked from [superpowers](https://github.com/obra/superpowers) `skills/<name>`
at <tag or commit>, MIT, Copyright (c) 2025 Jesse Vincent. Diverges from
upstream in: <one line per material change, from the diff in Step 2>.
```

`brainstorm` already has both; only confirm its `source:` version matches the
lock in `$S` and leave it. `boris` keeps its `source:` and gets no lock entry
(no installable upstream).

- [ ] **Step 4: Validate frontmatter**

```bash
~/.local/pipx/venvs/skills-ref/bin/python3 .agents/scripts/skills-check.py .agents/skills/*
just harness-generate && python3 scripts/agent-harnesses.py validate
```

Expected: both exit 0.

- [ ] **Step 5: Commit in two groups**

```bash
git add -A -- .agents/skills skills-lock.json
git commit -m "feat(skills): install unmodified superpowers skills through skills-lock.json" -- skills-lock.json <installed dirs>
git commit -m "docs(skills): record upstream provenance on forked superpowers skills" -- <forked SKILL.md files>
```

## Task 8: Verify the whole

- [ ] **Step 1: Gates**

```bash
just check
HOME="$PWD" just harness-check
just skills-check; echo "exit=$?"
```

Expected: `check` and `harness-check` exit 0; `skills-check` exits 0.

- [ ] **Step 2: Fresh-clone restore**

```bash
C=/private/tmp/claude-501/s/168201148806/scratchpad/clone && rm -rf "$C" && git clone -q --depth 1 --branch "$(git branch --show-current)" "$(git remote get-url origin)" "$C"
(cd "$C" && mise exec -- skills install --frozen-lockfile -a codex -y && git status --short | wc -l)
```

Expected: `install` succeeds and the final count is `0` (byte-identical to
the commit).

- [ ] **Step 3: Deploy and spot-check**

```bash
mise dot
ls -la ~/.agents/skills/conventional-docs | head -3
ls ~/.agents/.skill-lock.json 2>&1
```

Expected: the directory is deployed from the checkout; the lock symlink is
gone.

## Task 9: Retire the Plan

- [ ] **Step 1: Remove the Plan file**

```bash
git rm PLAN.md
```

- [ ] **Step 2: Commit**

```bash
id=2026-12-08-track-every-skill-source-in-the-skills-lock-file
git commit -m "plan: done $id" -- PLAN.md
```

- [ ] **Step 3: Record what shipped**

The repo keeps no `CHANGELOG.md`. Nothing further.

## Verification summary

- `just check`
- `HOME="$PWD" just harness-check`
- `bats tests/agent-harnesses.bats tests/justfile.bats`
- `python3 -m pytest tests/test_harness_skills.py`
- `just skills-check` exits 0
- Fresh clone + `skills install --frozen-lockfile` reproduces the tree

## Status

Ready to implement on `claude/youthful-almeida-353145`.

Tasks 1 and 2 are independent; 3 depends on 2; 4 on 3; 5 and 6 on 4;
7 on 1 and 3; 8 on all.
