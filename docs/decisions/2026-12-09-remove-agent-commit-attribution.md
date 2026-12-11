# Remove agent commit attribution

## Issue

Until `b15e2e4`, the generator and every per-harness context file instructed agents to append their own `Co-Authored-By` trailer, and `scripts/harness_capabilities.py` recorded the policy as the permanent divergence `git.attribution_trailer` ("Each harness stamps its own commit co-author identity"). The trailer is unwanted on this repository's commits. The removal commit emptied `DIVERGENCES` and dropped the instruction text without a decision record.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- The trailer text lived only in the generator (`scripts/agent-harnesses.py`) and the generated per-harness outputs (`.claude/CLAUDE.md`, `.codex/AGENTS.md`, `.omp/agent/APPEND_SYSTEM.md`, `.config/crush/shared-harness.md`); `.agents/harness/instructions.md` never carried it.
- Removing instruction text stops harnesses from being told to add a trailer. It does not switch off a harness's native attribution setting where one exists.
- Claude Code's native attribution is disabled in generated `.claude/settings.json`; crush's is disabled with `option attribution-trailer-style none` in the generated crushrc.

## Argument

Drop the trailer instruction and the `git.attribution_trailer` divergence, because with no per-harness trailer policy there is no divergence left to record. **Chosen.**

Keep the divergence and the per-harness trailers. **Rejected**: the trailer is not wanted on commits here.

## Architectural Decision

1. The generator no longer emits commit-attribution instructions into any harness output.
2. `git.attribution_trailer` is removed from `DIVERGENCES`, leaving it empty.
3. Native attribution switches are set only for Claude Code and crush. Codex, omp, opencode, pi, and antigravity have no switch configured; whether any of them emit a trailer natively is unverified and tracked as follow-up work in the generator, which agents may not edit.

## Positions

- **Remove the instruction and the divergence record.** Chosen.
- **Retain per-harness trailers.** Rejected as unwanted.

## Consequences

- Commits made through Claude Code and crush carry no agent trailer by either mechanism.
- Commits through codex, omp, opencode, pi, and antigravity carry no instructed trailer but may still carry a native one until each harness is checked and its native switch is set in the generator.
