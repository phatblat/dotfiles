---
name: new-project
description: "Use when invoked as $new-project or when creating a brand-new repository from scratch. Scaffolds mise tools, a just task surface, git hooks, the Conventional Docs set, agent skill configuration, standard repo files, and CI."
---

# New-Project Skill

Scaffold a brand-new repository so `mise` owns every pinned tool and `just`
owns every command — even where the language's package manager could run
scripts, because `just --list` is the discovery surface every harness and
human uses to find what a project can do. Four stacks are supported: Python
(uv), TypeScript (bun), Rust (cargo), and Go. Tool versions are never
hardcoded in this skill; they are resolved to the latest GA release at
scaffold time via `mise use --pin <backend>:<tool>@latest`, with the backend
looked up by `mise registry <tool>` (for example `aqua:casey/just`).

## When to Use

- The user asks to create a brand-new repository or project from scratch in
  one of the four supported stacks.
- Invoked explicitly as `$new-project`.

## When Not to Use

- Adding a justfile to an *existing* project — that is the `justfile` skill's
  job. Read it directly.
- Adding a `Brewfile` to a project — that is the `homebrew` skill's job.
- A stack outside Python/TypeScript/Rust/Go. Do not improvise a fifth
  template; tell the user the stack is unsupported.

## Inputs

Collect before starting, asking the user for whatever is not already given:

- **Project name** (kebab-case).
- **One-line description** (used in `README.md` and the skill's frontmatter is
  not touched — this is the *project's* description, not the skill's).
- **Stack**: Python, TypeScript, Rust, or Go.
- **Target directory**: defaults to the current directory when it is empty,
  otherwise `./<name>`. **Never scaffold over a non-empty directory without
  asking first** — confirm with the user before writing into a directory that
  already has files in it.
- **Go only**: module path, default `github.com/phatblat/<name>`; ask, and use
  the answer when given.

## Authority

Before writing or editing any justfile, read `~/.agents/skills/justfile/SKILL.md`
first — it is the source of truth for Just conventions (settings header,
`_default` recipe, the 10-recipe grouping threshold, the `outdated`/`upgrade`
pair, and mise scope flags). The per-stack templates in `references/` already
conform to it. Anything a template does not cover follows that skill.

Several sections implement fleet standards that are still proposals awaiting
review in `phatblat/dotfiles` `docs/decisions/`. When one is accepted with
changes, rejected, or superseded, update the matching section in the same
change:

| Section | Decision |
|---|---|
| Hooks, `hk.pkl`, `commitlint.config.mjs` | `2026-12-20-standardize-git-hooks-on-hk` |
| Conventional Docs, `CLAUDE.md` | `2026-12-20-standardize-conventional-docs-adoption` |
| Backend-prefixed `[tools]` keys | `2026-12-20-standardize-mise-tool-pins` |
| `.github/workflows/ci.yml` | `2026-12-20-standardize-the-ci-gate` |
| Release pointer in Agent Skills | `2026-12-20-standardize-release-automation` |

## Shared Sequence

Stack-independent steps, in order. Full stack-specific commands, manifests,
and file bodies live in `references/<stack>.md` — read the matching file
before step 2.

1. `mkdir -p <dir> && cd <dir>`, then `git init -b main`. The repository has
   to exist before the hooks and the Conventional Docs steps.
2. `mise use --pin <backend>:<tool>@latest …` for the stack's tool list (see
   the reference file) plus the shared hook tools (see "Hooks" below),
   always with the backend prefix. This creates `mise.toml` and installs the
   tools. Every `[tools]` key in the result carries its backend prefix; a
   bare key such as `just` or `rust` is a scaffold failure.
3. Append the stack's `[deps.*]` and `[settings]` blocks with their comments
   (see the reference file — Rust has neither, since no `mise deps` provider
   exists for cargo), then run `mise trust` and `mise fmt`.
4. Run the stack's native init (see the reference file).
5. Write `justfile` from the stack template, substituting the project name.
6. Write `.gitignore`, `README.md`, `LICENSE.md`, `.editorconfig`, `AGENTS.md`,
   `CLAUDE.md`, `hk.pkl`, `commitlint.config.mjs`, and
   `.github/workflows/ci.yml` from the shared templates below.
7. Write the Conventional Docs set (see "Conventional Docs" below).
8. Write the stack's one real test (see the reference file).
9. Run `just deps`, which installs the git hooks, then `git add -A` and
   create the initial commit with subject `feat: initial project scaffold`.
   The commit goes through the hooks; a rejected commit is a scaffold
   failure.
10. Run `just check` and report the result. A red `just check` is a scaffold
    failure, not a caveat — fix it before telling the user the project is
    ready.

## Hooks

Every stack gets hk as its hook manager and commitlint for commit subjects.

- Pin hk and commitlint in step 2: `npm:@commitlint/cli`, and hk under the
  backend spec `mise ls hk` shows is already installed on this machine, or
  `aqua:jdx/hk` when it is not installed. Python, Rust, and Go also pin
  `core:node`, because mise's `npm:` backend needs a JavaScript runtime to
  install commitlint; TypeScript already pins bun.
- Every stack's `deps` recipe ends with `hk install --mise`.
- `hk.pkl` is the shared template below. Its `pre-commit` hook runs
  `just format` and stages the result; its `commit-msg` hook runs commitlint.
- `commitlint.config.mjs` is the agent-commits config, fetched rather than
  retyped:

  ```bash
  gh api repos/phatblat/agent-commits/contents/commitlint.config.mjs \
    -H "Accept: application/vnd.github.raw" > commitlint.config.mjs
  ```

  Then add `decision`, `deploy`, `plan`, and `todo` to its `TYPES` array —
  the `conventional-docs` skill requires an adopting repository to accept
  its event types, and `release` is already there.

## Conventional Docs

Every new project adopts Conventional Docs from its first commit. Read
`~/.agents/skills/conventional-docs/SKILL.md` before this step; it owns the
content rules.

1. Run `doc init --no-commit`. It writes `CHARTER.md`, `DESIGN.md`,
   `ROADMAP.md`, and `CHANGELOG.md`, and the scaffold's single initial commit
   carries them. When `doc` is not on `PATH`, write the same four files by
   hand from the skill.
2. Fill `CHARTER.md`: the project's description under "Why this exists", and
   an `## Artifacts` table listing the four root documents and
   `docs/decisions/` as "none yet".
3. Write `.adr-dir` containing the single line `docs/decisions`.
4. Do not create `docs/decisions/`, `docs/backlog/`, `PLAN.md`, `TODO.md`, or
   `EVENTS.md`. Each appears with its first real entry.

## Agent Skills

A new project configures the shared skills; it never copies them. The skills
are installed in the developer's home and read their per-repository settings
from the `## Agent skills` block in `AGENTS.md` (template below). Do not
create `.agents/skills/`, `.claude/skills/`, or a skills lock file in the
project.

When the project will ship versions, add release automation by following
`~/.agents/skills/release/SKILL.md` after the scaffold is green.

## Shared File Templates

These files are identical across every stack except where noted.

### `LICENSE.md`

```markdown
The MIT License (MIT)

Copyright © <current year> Ben Chatelain

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### `.editorconfig`

```ini
root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
indent_size = 2
indent_style = space
trim_trailing_whitespace = true

# Trailing spaces have meaning in Markdown
[*.md]
trim_trailing_whitespace = false
```

Add a stack-specific override block at the end:

- Go: `[*.{go}]` with `indent_style = tab`.
- Rust and Python: `[*.{rs,py}]` with `indent_size = 4`.
- TypeScript: no override — the base 2-space block already applies.

### `README.md`

```markdown
# <name>

<description>

## Development

\`\`\`bash
just deps    # install pinned tools and dependencies
just check   # formatting, lint, types, tests
\`\`\`

`just --list` shows every recipe.

## License

MIT © Ben Chatelain
```

### `AGENTS.md`

```markdown
# Repository Guidelines

## Toolchain

`mise.toml` pins every tool; `just` is the only command surface. Prefer adding a
recipe over documenting a raw command, and run tools through the recipes so the
pinned versions are the ones that execute.

## Commands

- `just deps` — install pinned tools, project dependencies, and git hooks
- `just check` — the full gate: formatting, lint, types, tests
- `just test` — tests only
- `just outdated` / `just upgrade` — report, then apply, tool and dependency updates

## Agent skills

- **Commits**: [agent-commits](https://github.com/phatblat/agent-commits); `commitlint.config.mjs` is the authority on commit types and runs in the `commit-msg` hook.
- **Changelog**: `CHANGELOG.md` is hand-curated under [Keep a Changelog 2.0.0](https://keepachangelog.com/en/2.0.0/); add entries under `## [Unreleased]`.
- **Versioning**: releases follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html); tags are `vx.y.z`. The public API is not yet declared.
- **Docs**: [Conventional Docs](https://github.com/phatblat/conventional-docs); the Artifacts table in `CHARTER.md` says where each document lives.

## Conventions

- Formatting is owned by the formatter. Run `just format`; never hand-format.
- Add a test with every behavior change; `just check` must be green before pushing.
```

### `CLAUDE.md`

One line, so Claude Code imports the canonical file instead of a copy:

```markdown
[@AGENTS.md](AGENTS.md)
```

### `hk.pkl`

```pkl
amends "hk:/Config.pkl"

hooks {
  ["pre-commit"] {
    fix = true
    stash = "git"
    steps {
      ["format"] {
        check = "just format-check"
        fix = "just format"
      }
    }
  }
  ["commit-msg"] {
    steps {
      ["commitlint"] {
        check = "commitlint --edit {{commit_msg_file}}"
      }
    }
  }
}
```

The hook calls the recipes, so the justfile stays the only place a formatter
command is written. `HK=0 git commit …` skips the hooks once.

### `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: jdx/mise-action@3c2e0cf82a5b2e5249f0d3635a4d83d0ae861518 # v4.2.5
      - run: just deps
      - run: just check
```

The action's own `mise install` auto-trusts the project config, which is what
makes the `[settings] experimental = true` block take effect for `mise deps`
in CI. Do not also pass `experimental: true` to the action — one source of
truth.

## Conventions That Hold Across Every Stack

- Versions are resolved at scaffold time by `mise use --pin <tool>@latest`.
  Never copy a version number out of this skill or a reference file.
- Every stack crosses the `justfile` skill's 10-recipe grouping threshold, so
  **every** recipe carries a `[group(...)]` attribute and the groups are
  separated by `#\n# <name> group recipes\n#` comment blocks. Group order:
  `configuration`, `build`, `checks`, `tests`.
- Group assignment: `deps`, `format`, `clean`, `outdated`, `upgrade` →
  `configuration`; `build`, `run` → `build`; `format-check`, `lint`,
  `typecheck`, `check` → `checks`; `test` → `tests`.
- `format` and `format-check` always also run `mise fmt` / `mise fmt --check`
  and `just --fmt` / `just --fmt --check`, so the project's own config files
  are held to the same gate.
- `outdated` never writes and tolerates the "updates found" non-zero exit via
  the `-` line prefix; `upgrade` masks nothing.
- `upgrade` deliberately uses `mise upgrade --local --bump --yes` (and, for
  TypeScript, `bun update --latest`). The `justfile` skill's default is
  range-preserving, but these pins are exact, so without `--bump` the recipe
  would be a no-op — this is a deliberate deviation from that skill's default,
  made because every tool this scaffold pins is pinned to an exact version.
- `clean` uses a fixed artifact list and no `git ls-files` guard, because the
  scaffold writes the matching `.gitignore` in the same run and every listed
  path is ignored. `deps` restores everything `clean` removes.
- `deps` installs the git hooks, so a fresh clone is hooked after the one
  command every contributor already runs.
- Every `[tools]` key in `mise.toml` is backend-prefixed. The reference
  files show the keys exactly as `mise use` writes them.
- No `[project.scripts]`-style indirection in recipes: write the real command
  a recipe needs directly, never a wrapper script the package manager exposes.

## Do NOT

- Hardcode a tool version anywhere in a scaffolded file. Every version comes
  from `mise use --pin <tool>@latest` at scaffold time.
- Use `npm run`/`bun run`/`uv run` *script* indirection in a recipe when the
  underlying command can be written directly in the justfile.
- Add a recipe for a tool the project does not install.
- Put a machine-wide package manager invocation in the project justfile —
  only project-scoped, mise-pinned tools belong there.
- Copy a shared skill into the project, or create a project-level skills
  directory. Skills are configured in `AGENTS.md` and installed in the
  developer's home.
- Hand-type the commitlint config. Fetch it, then extend its type list.
- Leave a `.python-version` file behind; `mise.toml` is the single source of
  the pinned interpreter.
