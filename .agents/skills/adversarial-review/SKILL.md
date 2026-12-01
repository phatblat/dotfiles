---
name: adversarial-review
description: "Get a one-round, fresh-context critique of a design decision from an assigned opposing position before presenting it. Use before recommending an architecture, design, or technology change (replace X with Y, adopt, migrate, restructure, rewrite), or when asked for an adversarial review, red team, or devil's advocate pass. Not for code diffs (requesting-code-review) or interviewing the user (grilling)."
---

# Adversarial Review

Required before presenting a design or architecture recommendation. One fresh-context subagent argues against the proposal from one assigned position; you answer every objection, in one round.

## 1. Assemble the inputs

Collect exactly these, and nothing else:

- **Proposal**: one sentence stating the decision, in the form "replace X with Y" (or "adopt X for Y", "move X from A to B"). Strip every justification, benchmark, and reason you have for it. The reviewer must reconstruct or attack the case on its own.
- **Architecture doc**: `docs/architecture/<subsystem>.md` for the subsystem the proposal changes, if it exists. If it does not, use the first that exists: the Design artifact named in `docs/charter.md`'s Artifacts table, then the `AGENTS.md` (or `CLAUDE.md`) section describing that subsystem. If none exists, pass `none`, and include the line "No architecture doc exists for this subsystem; treat any constraint the proposal implies as undocumented." in the prompt.
- **Affected code**: the repository-relative paths of the files the proposal would change or delete. Paths only, no excerpts. For greenfield proposals that only add new files, list the existing caller or integration-point files to inspect, or pass `none`.
- **Position**: exactly one of the two below, chosen by this rule. If the proposal's justification (the part you stripped) rests on a constraint such as latency, throughput, memory, cost, a scale or rate limit, a compliance rule, or a deadline, assign **"The binding constraint is wrong or unmeasured."** Otherwise assign **"The smallest possible change is better."** When assigning **"The binding constraint is wrong or unmeasured."** and **Architecture doc** is `none`, name the claimed constraint category or target in the bare **Proposal** premise (without arguments or benchmarks) so the reviewer knows which constraint is in question.

## 2. Spawn the reviewer

Spawn exactly one subagent with a fresh context. Do not review your own work in this context instead.

- Claude Code: the `Agent` (`Task`) tool with `subagent_type: "general-purpose"`.
- OMP: the `task` tool with one task item, `agent` omitted.
- Codex and other hosts: the host's subagent spawn tool with its default agent.

Use this prompt verbatim, filling in the four placeholders:

```
You are an adversarial reviewer. Argue the assigned position as strongly as the evidence allows. Read files; do not edit anything.

Proposal: <PROPOSAL>
Architecture doc: <DOC PATH or "none" plus the missing-doc line>
Affected code: <PATHS, one per line>
Assigned position: <POSITION>

Read the architecture doc and the affected code, and follow call sites as far as you need. Return, in under 400 words:

1. Objections: your three strongest, numbered. Each must cite a constraint (from the doc or the code), a measurement, or a code path (file:line). Drop any objection that would apply to any proposal.
2. Unmeasured claims: claims the proposal depends on that nobody has measured, each with the measurement that would settle it.
3. Verdict: exactly one of proceed / proceed with changes / stop, with one sentence of reason.
```

If the host cannot spawn subagents, say so, do the critique yourself as a separate pass that follows the same prompt, and label the result **Self-review (no subagent available)**.

## 3. Answer the review

- Answer every objection. Either accept it and revise the proposal, or rebut it with evidence: a file:line, a command you ran and its output, or a measurement. "I disagree" is not a rebuttal.
- For each unmeasured claim, either measure it now and give the result, or mark it `unmeasured` in the output.
- One round only. Do not re-spawn the reviewer to get a better verdict, and do not send it follow-up questions. If the reply runs past 400 words or breaks format, use it as it is.

## 4. Output

Present the recommendation with this section appended:

```
### Adversarial review
Position assigned: <position>
Reviewer verdict: <verdict>  (or: Self-review (no subagent available))

| # | Objection (summary) | Response | Status |
|---|---|---|---|
| 1 | ... | accepted: <revision> / rebutted: <evidence> | resolved / unresolved |

Unmeasured claims: <claim — measured: result | unmeasured>

Unresolved objections (verbatim):
<each unresolved objection exactly as the reviewer wrote it, or "None">
```

An objection is resolved only if you accepted it and revised, or rebutted it with evidence. Everything else is unresolved and appears verbatim. If the verdict is `stop` and any objection is still unresolved, say so in the recommendation's first sentence.
