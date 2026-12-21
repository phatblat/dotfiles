# Repo PR Templates

Shared detection, selection, and application rules for repository-defined PR templates. Used by `$pr-create` and `$pr-update-desc`.

## Detection

Read-only lookup, run in parallel with diff inspection. Check GitHub's template locations in order:

- Single template: `pull_request_template.md` (or `.txt`) in the repo root, `docs/`, or `.github/`
- Multiple templates: every `*.md` in `.github/PULL_REQUEST_TEMPLATE/`
- **Picker file**: a root/`.github`/`docs/` single template whose content is only links of the form `?quick_pull=1&template=<file>` — it routes to the `.github/PULL_REQUEST_TEMPLATE/` files; treat it as the multiple-templates case and never use the picker itself as the body format.

Read every candidate template found (full content, including any YAML frontmatter). Also read repo-local `AGENTS.md` (or `CLAUDE.md` / `.cursorrules` if present) and note any PR-template or PR-format guidance it carries. Do not select a template yet — selection happens at body generation, because the commit log can flip the choice.

## Selection Precedence

Apply in order (first match wins):

1. Repo-local `AGENTS.md` explicitly mandates a template or required PR format → follow that; an explicit mandate (e.g. "always use release.md", required extra sections, sign-off blocks) overrides the rules below.
2. Exactly one template found → use it.
3. Version-only bump in the branch log (single commit, message matches a version-bump pattern like `bump version` / `chore(release): v<semver>` / `version <semver>`) and a release-named template exists (e.g. `release.md`) → use the release template.
4. Otherwise prefer a feature/change-named template (e.g. `feature.md`, `change.md`, `bug_fix.md` matching the change type from commit prefixes) when one exists.
5. Still ambiguous (several plausible non-release templates) → ask the user which template applies, one question with the candidate names, before drafting.
6. No template found and `AGENTS.md` carries no PR-format guidance → record "no template found"; the pr-style default body applies, with any `AGENTS.md` PR conventions (required sections, trailers, sign-offs) layered on as extra requirements.

## Common Application Rules

- If a template was selected: use its body structure **instead of** the `pr-style` default body. Fill every template section with real content derived from the branch log/diff; a template section left as an unfilled placeholder or TODO is a blocker — report it rather than posting an unfilled template.
- If the template begins with YAML frontmatter (`---` fenced), strip it from the PR body. Caller skills define which frontmatter keys (`labels:`, `title:`, etc.) they honor.
- If no template: generate the body per `pr-style`, plus any `AGENTS.md` conventions per Selection Precedence rule 6.
