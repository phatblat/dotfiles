# Support cacheWrite pricing in sync-casper-models

Priority: Low
Size: M
After: confirm-casper-cachewrite-billing-for-glm-5-4-and-amazon-ergo
Decision: none

## Problem

`Cost` in `scripts/sync-casper-models.py` is a 3-tuple `(input, output, cacheRead)`, and both `rewrite_cost()` and `lines_of_new_block()` hardcode `cacheWrite: 0` when writing `.omp/profiles/casper/agent/models.yml`. `MANUAL_PRICES` already documents non-zero cache-write rates in comments for `glm-5.4` (`$1.925/1M`) and `amazon-ergo-1.0` (`$1.375/1M`), so OMP usage and cost tracking undercounts prompt cache creation on those routes.

## Outcome

`scripts/sync-casper-models.py` supports an optional fourth `cacheWrite` rate in `Cost` / `MANUAL_PRICES` (defaulting to `"0"` when omitted or absent from Fireworks Standard pricing), `rewrite_cost()` and `lines_of_new_block()` emit that `cacheWrite` value into `.omp/profiles/casper/agent/models.yml` for `glm-5.4` and `amazon-ergo-1.0`, and `tests/test_sync_casper_models.py` covers non-zero `cacheWrite` preservation and rewriting.

## Notes

- Related: [remove-stale-qwen3-8-max-mapping-from-sync-casper-models](remove-stale-qwen3-8-max-mapping-from-sync-casper-models.md) — both edit `scripts/sync-casper-models.py` and `tests/test_sync_casper_models.py`.
- Surfaced during review of `phatblat/dotfiles#684` (merged before posting).
- Check `scripts/sync-casper-models.py` (`MANUAL_PRICES["amazon-ergo-1.0"]` and `MANUAL_PRICES["glm-5.4"]`) and verify whether Casper bills cache writes for both models.
- Probe gate: confirm via Casper billing/usage logs from a cached session that `amazon-ergo-1.0` and `glm-5.4` actually bill cache writes and that OMP tracks `cacheWrite` before widening `Cost`.
