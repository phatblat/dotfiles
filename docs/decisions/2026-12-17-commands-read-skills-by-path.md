# Commands read their skill by path first

## Issue

A native command such as `/pr:resolve-review-feedback` is a three-hop chain: the generated native stub says "Execute the shared command prompt from `<path>`", the shared command says "Invoke the `resolve-review-feedback` skill" with no path, and only the skill holds the procedure. Nothing forces the agent to take the pathless hops. `resolve-review-feedback` carries an `agents/openai.yaml` sidecar with `allow_implicit_invocation: false`, so Claude Code blocks the model's Skill-tool call and Codex hides the skill from its catalog. An agent invoked via `/pr:resolve-review-feedback` replied to review threads but never resolved them because it never opened the skill. A wrapper skill, `pr-resolve-review-feedback`, adds a fourth, equally pathless pointer to the same skill. `pr/create`, `pr/update-desc`, and `ci/fix` additionally duplicate (and have drifted from) their implementation skills.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- No harness auto-loads a skill a prompt names, and no include syntax works across Claude, OMP, OpenCode, and Pi command bodies (OpenCode does not expand `@path` in stored templates).
- A file read by absolute path is the one mechanism every harness supports, including Claude Code for manual-only skills.
- `scripts/agent-harnesses.py` is control plane; the generator change is applied by the owner.
- `pr-*`, `git-*`, and `work-*` skills other than the wrapper hold their full procedure and are its only home.

## Argument

Inline the shared prompt into the generated native commands, open every skill-backed command with a read-by-path sentence, and delete the wrapper skill. **Chosen.** It removes the pointer hop, makes the first instruction the agent sees an ordered read of the skill, and fixes `ci/fix`, `git/worktree`, and `plan/worktree` together.

A read-first line in the one command only. **Rejected**: leaves the same bug in the other pathless commands and keeps the pointer hop.

Claude `@path` includes. **Rejected**: not portable, and OpenCode does not expand them.

Deleting the other `pr-*` skills. **Rejected**: they are the procedures.

## Architectural Decision

1. Make `resolve-review-feedback` handle a missing target (Mode 0).
2. Every skill-backed shared command opens with ``Before any other action, read `~/.agents/skills/<skill>/SKILL.md` in full with your file-read tool and follow it.``; `pr/create`, `pr/update-desc`, `ci/fix`, and `pr/resolve-review-feedback` become stubs, the last with a "Done means" line.
3. Delete the `pr-resolve-review-feedback` wrapper skill and its generated Claude pointer.
4. Add a bats test that pins the read-first sentence in commands and adapters.
5. Change the generator so Claude, OpenCode, OMP, and Pi adapters carry the shared prompt body instead of a pointer.

## Positions

- **Inline plus read-first plus delete the wrapper.** Chosen.
- **Read-first line in one command only.** Rejected.
- **`@path` includes.** Rejected.
- **Delete other `pr-*` skills.** Rejected.

## Consequences

- The `pr-resolve-review-feedback` alias goes away in Codex, Claude skills, OMP/Pi `/skill:`, and Antigravity.
- Native command adapters now carry the prompt itself.
- The Claude skill pointer hop (`.claude/skills/<n>` to the shared skill) remains.
- `mise dot` does not prune, so `~/.claude/skills/pr-resolve-review-feedback/SKILL.md` must be removed by hand after deploy.
