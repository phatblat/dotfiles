# Confirm Casper cacheWrite billing for glm-5.4 and amazon-ergo

Priority: Low

## Problem

`MANUAL_PRICES` in `scripts/sync-casper-models.py` notes non-zero cache-write rates for `glm-5.4` (`$1.925/1M`) and `amazon-ergo-1.0` (`$1.375/1M`), while `rewrite_cost()` and `lines_of_new_block()` hardcode `cacheWrite: 0`. Before widening `Cost` to a 4-tuple, live Casper billing/usage logs need to confirm whether Casper actually bills cache writes for both models and whether OMP accounts for `cacheWrite`.

## Outcome

Casper billing/usage logs from a cached session confirm (or refute) that `amazon-ergo-1.0` and `glm-5.4` bill cache writes and that OMP tracks `cacheWrite`, the finding is recorded in [support-cachewrite-pricing-in-sync-casper-models](support-cachewrite-pricing-in-sync-casper-models.md) (or that item is deleted if cache writes are not billed), and this item is deleted.

## Notes

Owner action: an autonomous run never takes this item; delete it once done.
