# Remove stale qwen3.8-max mapping from sync-casper-models

Priority: Unprioritized

## Problem

`qwen3.8-max` was removed from `.omp/profiles/casper/agent/models.yml` when it disappeared from Casper's `/v1/models` catalog, leaving a stale `"qwen3.8-max": "qwen3p8-max"` entry in `CASPER_TO_FIREWORKS` inside `scripts/sync-casper-models.py`.

## Outcome

`"qwen3.8-max"` is confirmed retired from Casper's `/v1/models` catalog and removed from `CASPER_TO_FIREWORKS` in `scripts/sync-casper-models.py` (or retained with an explanatory comment if its catalog absence was transient), with `python3 tests/test_sync_casper_models.py` passing.

## Notes

- Surfaced during review of `phatblat/dotfiles#684` (merged before posting).
