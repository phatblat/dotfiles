# Release variants

Each variant keeps the contract in `SKILL.md` and changes only what is listed here. Start from `references/rust-tool.md` for the recipe and workflow shapes; these sections say what to replace. None of them changes the rule that the workflow's publishing job ends in `just release`.

## Single-runner releases

When one runner can produce everything (GoReleaser cross-compiles, a package publishes from one place, an action ships no build), drop the `pending` and `build` jobs and `release-build`. The workflow is one job with `contents: write`: checkout, `jdx/mise-action`, `just deps`, `just release`. `just release` still starts with `release-pending` and exits 0 when nothing is pending.

## Go binary via GoReleaser

- **Version of record:** a `VERSION` file, or the constant the binary reports. `release-version` prints it; `release-prepare` rewrites it.
- **Checkout:** GoReleaser needs full history and tags, so the checkout step sets `fetch-depth: 0`.
- **`release` body:** GoReleaser publishes the tag that points at `HEAD`, so the recipe pushes the tag first and passes the changelog section as the notes.

  ```bash
  git tag "v${version}"
  git push origin "v${version}"
  goreleaser release --clean --release-notes "$notes"
  ```

- **Assets:** GoReleaser's archive and checksum naming is set in `.goreleaser.yaml`. Keep whatever names existing installers pin.
- **Partial publish:** the tag is pushed before GoReleaser runs, so a failed `goreleaser release` leaves the tag and `release-pending` reports nothing pending. Delete any draft or partial GitHub release GoReleaser left (`gh release delete v<version> --yes`), delete the tag on `origin` (`git push origin --delete v<version>`), fix the cause, and re-run the workflow.

## Package on semantic-release

semantic-release computes the version from commits, but it publishes tag-only: it never commits back to `main`. The version and the changelog land by pull request exactly as in the Rust contract, so a branch that requires pull requests needs no bypass actor.

- **Plugins:** `@semantic-release/commit-analyzer`, `@semantic-release/release-notes-generator`, `@semantic-release/github`, and the npm plugin only when it applies. No `@semantic-release/git`, no `@semantic-release/changelog`, and no script that edits `CHANGELOG.md`.
- **`release-prepare <version>`:** as in the Rust contract, with the version semantic-release would choose. Get it from `bun x semantic-release --dry-run --no-ci --branches "$(git branch --show-current)"`, which prints `The next release version is X.Y.Z`; the recipe writes it to `package.json`, renames `## [Unreleased]`, runs `just check`, and commits `release: v<version>`.
- **`release-pending`:** as in the Rust contract, reading the version from `package.json`.
- **`release` body:** exit 0 when `release-pending` prints nothing. Otherwise run semantic-release in dry-run mode on `main` and fail unless its next version equals the manifest version, so a change merged after `release-prepare` cannot publish a different number than the changelog names. Then run it for real, for example `bun x semantic-release`.
- **Trigger:** push to `main` with no `paths` filter, plus `workflow_dispatch`.
- **Commit types:** the analyzer's release rules have to match the repository's commit convention. A repository on agent-commits maps its types explicitly; the default Angular preset does not know them. `release` maps to no release, so the merged `release: v<version>` commit does not change the computed version.
- **Release notes:** the GitHub release body is semantic-release's generated notes. To publish the changelog section instead, as the contract prefers, set the github plugin's notes from `## [<version>]` in `CHANGELOG.md`.
- **Registry publish:** include the npm plugin only when something installs the package from npm. A publish step with no token fails every release.
- **Partial publish:** semantic-release pushes the tag before its publish plugins run, and on the next run treats that tag as the last release. When a publish step fails after the tag, a re-run finds nothing to release. Finish the release by hand from the same tag (`gh release create v<version> --verify-tag --notes-file <notes>`, or the registry publish that failed), or delete the tag on `origin` and re-run once the cause is fixed.

## GitHub Action with floating tags

Consumers reference an action as `owner/repo@v1` or `@v1.2`, so those tags must move to each new release.

- **Version of record:** `package.json` for a JavaScript action; a `VERSION` file otherwise.
- **Built output:** a JavaScript action runs from committed `dist/`. `release-prepare` rebuilds it and includes it in the `release: v<version>` commit, so the tagged commit contains what consumers execute.
- **`release` body:** publish the exact version first, then move the floating tags to the same commit.

  ```bash
  sha="$(git rev-parse HEAD)"
  gh release create "v${version}" --target "$sha" --title "v${version}" --notes-file "$notes"
  major="v${version%%.*}"
  minor="v${version%.*}"
  git tag --force "$major" "$sha"
  git tag --force "$minor" "$sha"
  git push --force origin "refs/tags/${major}" "refs/tags/${minor}"
  ```

- **Order matters:** if the floating tags moved first and the release failed, consumers on `@v1` would already be running an unpublished version.
- **Tag rulesets:** a ruleset that blocks tag updates must exclude the `v<major>` and `v<major>.<minor>` patterns, and still protect `v<major>.<minor>.<patch>`.
- **Pre-releases:** a version with a pre-release suffix does not move the floating tags. `release-prepare`'s version check accepts only `X.Y.Z`, so this needs a deliberate change to support.
- **Credentials:** the force-push uses the checkout's persisted token, so the job needs `contents: write` and the default `persist-credentials`.
- **Partial publish:** with no assets, `gh release create` makes the release and the tag in one request. If the floating-tag push fails afterwards, the release is out but `@v<major>` still points at the previous one, and a re-run exits at `release-pending`. Move the floating tags by hand: run the recipe's `git tag --force` and `git push --force` lines with `sha` set to the commit `v<version>` points at.
