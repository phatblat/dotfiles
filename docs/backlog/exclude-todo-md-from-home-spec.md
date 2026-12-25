# Exclude TODO.md from home spec

Priority: Medium
Size: S
Decision: none

## Problem

`REPO_ONLY` in `scripts/home_spec.py` excludes `"PLAN.md"` (line 63) so branch-scoped plans never deploy to `$HOME`, but omits `"TODO.md"`. Committing a Conventional Docs `todo: sync` checkpoint causes `hk`'s `generate` step (`scripts/home_spec.py generate`) to add `[dotfiles."~/TODO.md"]` into `.config/mise/conf.d/dotfiles.toml`, violating the single-artifact rule for `todo:` commits and leaving an unpruned `~/TODO.md` symlink after `todo: clear` if `mise dot apply` runs on that branch.

## Outcome

`"TODO.md"` is added to `REPO_ONLY` in `scripts/home_spec.py`, `tests/test_home_spec.py` asserts that tracked `PLAN.md` and `TODO.md` are excluded from the generated spec, and committing `TODO.md` leaves `.config/mise/conf.d/dotfiles.toml` unchanged with `bats tests/python-scripts.bats` and `just home-spec-check` passing.

## Notes

- Observed live during the 2026-12-25 backlog grooming session when `todo: sync` modified `.config/mise/conf.d/dotfiles.toml`.
