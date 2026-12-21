---
name: justfile
description: "Use when invoked as $justfile or when creating, editing, reviewing, or adding recipes to a justfile, Justfile, or *.just file."
---

# Justfile Skill

Generate or update a project's `justfile`, `Justfile`, or `*.just` file following
the conventions below. This skill is the single source of truth for Just
task-runner conventions across every coding agent; harness-specific rules load
it rather than repeating it.

## When to Use

- Project initialization (new repo setup) — check for a justfile and offer to
  create one
- User asks to add a justfile, `Justfile`, or recipes to a `*.just` file
- User asks to add build/test/lint/format automation to a project
- Reviewing an existing justfile for convention drift

## Process

### Step 1: Detect Project

Determine the project type by checking for key files:

| File(s)                        | Project Type |
|---------------------------------|--------------|
| `Cargo.toml`                    | Rust         |
| `package.json`                  | Node.js      |
| `pyproject.toml`, `setup.py`    | Python       |
| `go.mod`                        | Go           |
| `build.gradle*`, `pom.xml`      | JVM          |
| `*.xcodeproj`, `Package.swift`  | Swift/Apple  |
| `Makefile` (alone)              | C/C++        |
| `Gemfile`                       | Ruby         |
| `mix.exs`                       | Elixir       |

If multiple indicators exist, note the primary language. Detect the specific
toolchain in use (e.g. `uv` vs `pip` for Python, `pnpm` vs `npm` for Node) from
lockfiles and config so generated recipes call real, project-specific commands
— never placeholders.

### Step 2: Check for an Existing File

Just accepts either `justfile` or `Justfile` as the conventional entry-point
filename — never both. On this repository's filesystem (case-insensitive
macOS/APFS by default), the two names collide as the same file, so pick one
and stay consistent within a project. A `*.just` file is used only when
referenced explicitly via `--justfile`/`import`/`mod`.

```bash
ls justfile Justfile *.just 2>/dev/null
```

- **Existing root file found**: Read it, then offer to add missing standard
  recipes or fix convention violations. Preserve every working recipe; never
  rewrite one you weren't asked to change.
- **Existing `*.just` file being edited**: apply the same conventions to it.
  Only the file that `just` treats as the entry point (`justfile`/`Justfile`)
  needs the settings block and `_default` recipe; an imported `*.just` file
  does not repeat them.
- **Missing**: Generate a new one (Step 3). Default to lowercase `justfile`
  unless the project already prefers `Justfile` or the user asks for it.

### Step 3: Generate or Update

Load `references/recipe-templates.md` for the recipe and language template catalog, then apply the matching recipes to the project's `justfile`.

### Step 4: Rename Suggestions

When actively editing an existing justfile for another reason, check for these
recipe names and suggest the clearer convention:

| Existing   | Suggest    | Why |
|------------|------------|-----|
| `install`  | `deps`     | Installs dependencies, not the app. |
| `update`   | `upgrade`  | `update` doesn't say what gets updated; `upgrade` pairs with `outdated`. |

Before suggesting the `update` → `upgrade` rename, read the recipe body: if it
only *reports* available updates rather than applying them, it is really an
`outdated` recipe and should be renamed to that instead.

Only surface these as suggestions during an active edit to the file; never open
a change, PR, or commit solely to perform a rename.

### Step 5: Write and Verify

1. Write the file.
2. Run `just --fmt --justfile <path>` to normalize formatting.
3. Run `just --list --justfile <path>` (or `just --justfile <path>` for the
   default recipe) to verify it parses correctly and lists the expected
   recipes.
4. Report what was generated or changed.

## Conventions Reference

- Kebab-case recipe names.
- `[group('name')]` attributes and separating comment blocks only once the
  file has 10 or more non-default recipes; omit both below that threshold.
- `[script]` attribute plus `set -euo pipefail` for multi-line Bash recipes.
- Prefer per-line `@` over per-recipe/global `set quiet` when only some lines
  in a recipe should be silent.
- Prefer `{{ name }}` interpolation over `export NAME := ...`; reserve
  `export` for values a spawned process must read from its environment.
- `outdated` never writes; `upgrade` applies updates and re-syncs the
  environment. `upgrade` goes in `configuration` beside `deps`; `outdated` goes
  in the file's informational group when it has one. Neither goes in `checks`.
- Tolerate the "updates found" non-zero exit in `outdated` (`-` line prefix, or
  `|| true` inside a `[script]` recipe); never mask failures in `upgrade`.
- `generate` writes derived artifacts and lives in the `build` group; `build`
  depends on it so one command reproduces every checked-in-source output.
- Build artifacts are both gitignored by the repo's own `.gitignore` and
  purged by `clean`; `clean` never deletes tracked files, is scoped to
  enumerated repo roots, excludes expensive-to-restore data, and round-trips
  with `deps`.

## Do NOT

- Add recipes for tools the project doesn't use.
- Add a `deploy` recipe without knowing the deployment target.
- Overwrite an existing justfile without asking.
- Include placeholder commands — every recipe must run something real.
- Add global `set quiet` or global `set export`.
- Use `[script]` for the one-line `_default` recipe.
- Put a machine-wide package manager (`brew upgrade`, `brew outdated`, OS
  package managers, `mise use --global`) in a project justfile. Manifest-scoped
  Homebrew (`brew bundle install --file=Brewfile --no-upgrade`) is fine.
- Rely on an implicit `mise` scope, or abbreviate `--local`/`--bump` to `-l`.
- Let `outdated` mutate a lockfile, manifest, or installed dependency tree.
- Add a `clean` recipe that runs `git clean -X`, or one that `find`s from
  `$HOME`.
- Purge a build output that no recipe can regenerate, or a dependency tree
  that `deps` does not restore.
- Ignore a build artifact without also purging it in `clean`, or rely on a
  tool's self-written `.gitignore` instead of the repo's.
