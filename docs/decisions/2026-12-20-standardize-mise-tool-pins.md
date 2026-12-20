# Standardize mise tool pins

## Issue

Eleven of thirteen fleet repos pin tools with mise, but not the same way. Rust is pinned at 1.98.1, 1.99.1, and 1.100.1 across `cmt`, `wt`, and `ness`; `just` is 1.58.0, 1.59.0, or `latest`; most repos use bare registry names; `phatlab` and `agentic-review` float on `latest` or a major version; `ground-control` and `phathub` have no mise config. Only `dotfiles` and `wave-rider` have a Renovate config, so every other pin moves only when someone remembers. The fleet and its exception mechanism are defined in [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- The shared harness instructions already require a backend prefix on every mise tool and prefer `aqua:` over `asdf:` or `vfox:`. This repository's own config follows it for 148 entries and breaks it for four (`bun`, `dart`, `node`, `rust`). Of the eleven fleet repos with a mise config, only `cmux-board` has no bare name.
- This repository keeps no `mise.lock`, by decision, and relies on `minimum_release_age`.
- Renovate's mise manager reads `mise.toml` and `.mise.toml`, resolves short names through the mise registry, and supports the `aqua`, `npm`, `cargo`, `pypi`, and GitHub-release style backends. `vfox:` tools are not in its datasource list.
- The Renovate app is installed on the `LogDashG` organization. Whether it is installed on the `phatblat` account for all fleet repos has not been confirmed.

## Argument

Pin exactly, name the backend, and let Renovate move the pins from one shared preset. **Chosen.** Exact pins without automation are what produced three Rust versions in three repos; automation without exact, prefixed pins gives Renovate nothing unambiguous to bump.

## Architectural Decision

1. Every fleet repo that runs any tool has a root `mise.toml`. `.mise.toml`, `.tool-versions`, `.python-version`, `.nvmrc`, and `rust-toolchain.toml` are not used.
2. Every `[tools]` entry carries its backend prefix (`aqua:casey/just`, `core:rust`, `npm:prettier`) and an exact version. `latest`, a bare major, and a range are not used.
3. `just` is pinned in every fleet repo's `mise.toml`.
4. Every fleet repo has a `renovate.json` that extends one shared preset published from this repository. The preset enables the mise manager, groups mise tool updates, pins GitHub Actions by digest, and sets a minimum release age.
5. A repo adds to `renovate.json` only what the preset cannot know (a custom regex manager, a repo-specific group).
6. Exceptions at acceptance: `phatlab` keeps `vfox:mise-plugins/vfox-gcloud` until an `aqua:` or other supported backend for the Google Cloud SDK is confirmed; Renovate will not bump it.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `dotfiles` | Prefix `bun`, `dart`, `node`, and `rust`. |
| `agent-commits` | Prefix `git-cliff`. |
| `wt`, `cmt` | Prefix `just` and `rust`. |
| `ness` | Prefix `rust`. |
| `agentic-review` | Rename `.mise.toml` to `mise.toml`; prefix every tool; pin `node` and `golangci-lint` exactly. |
| `conventional-docs` | Prefix `bun`, `hugo`, `just`, and `rust`. |
| `skills` | Prefix `bun`, `just`, `python`, and `uv`. |
| `phatlab` | Prefix every tool; replace `latest` on `just` and `uv` and the major-only `node` and `python` pins with exact versions. |
| `wave-rider` | Prefix the bare tools; delete `.python-version`. |
| `ground-control`, `phathub` | Add `mise.toml`. `ground-control` pins Rust, Node, and `just`; `phathub` pins `just` and whatever its scripts call. |
| all but `dotfiles`, `wave-rider` | Add `renovate.json` extending the preset. |

Other work:

- Publish the preset from this repository and reduce this repository's `renovate.json` and `wave-rider`'s to an `extends` plus their local rules. The preset's reference syntax for a non-default path has to be confirmed against Renovate's docs when it is written.
- Confirm the Renovate app covers every fleet repo under `phatblat`.
- After convergence, the first Renovate run will open one grouped pull request per repo; Rust and `just` land on one version fleet-wide.

Skill changes owed:

- `new-project`: write `renovate.json` in its shared sequence. It pins exactly with a backend prefix, and its stack references now show prefixed keys; they showed bare ones when most of the fleet was scaffolded.
- `justfile`: no change; its `outdated`/`upgrade` rules already assume exact pins.

## Positions

- **One shared mise config included from every repo.** Rejected: a repo must build from its own checkout, and stacks differ.
- **Adopt `mise.lock`.** Rejected: contradicts this repository's existing decision and does not address version drift between repos.
- **Dependabot.** Rejected: no mise ecosystem support, which is the dimension that drifted.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, exceptions, audit.
- [Renovate mise manager](https://docs.renovatebot.com/modules/manager/mise/) — file patterns, datasources, short-name resolution.
