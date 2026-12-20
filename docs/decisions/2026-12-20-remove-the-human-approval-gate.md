# Remove the human-approval gate

## Issue

Spec [001-self-improvement-loop](../specs/001-self-improvement-loop.md) item 6 added `.github/workflows/human-approval.yml`: a pull request labeled `agent-authored` fails the `human-approval` check until a `human-approved` label is added. Ruleset 13542903 ("Default branch") lists `human-approval` as a required status check alongside `lint`, `test`, and `harness-parity`, so every agent-authored pull request needs a manual labeling step before it can merge. The workflow's own header concedes the label does not prove a human applied it: any agent holding a repository token can add `human-approved` through the API.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- Ruleset 13542903 keeps its `pull_request` rule and the `lint`, `test`, and `harness-parity` required checks; only `human-approval` is removed from `required_status_checks`.
- The ruleset change is applied through the GitHub API before the workflow deletion merges; otherwise the pull request deleting the workflow waits forever on a check that no longer runs.
- Spec 001 is an approved historical record and is not edited; this decision supersedes its item 6.

## Argument

Remove the workflow, the required check, and both labels. **Chosen.** The gate adds a manual step to every agent-authored pull request while providing no proof of human review, since the sign-off label is applicable by the same token the agent uses.

Keep the gate. **Rejected** by the owner: the per-pull-request labeling step is no longer wanted.

## Architectural Decision

1. Delete `.github/workflows/human-approval.yml`.
2. Remove `human-approval` from the `required_status_checks` of ruleset 13542903, leaving `lint`, `test`, and `harness-parity`.
3. Delete the `agent-authored` and `human-approved` repository labels.
4. Drop the `human-approval.yml` entry from the CI summary in `AGENTS.md`.

## Consequences

- Agent-authored and human-authored pull requests pass through the same gate: a pull request plus green `lint`, `test`, and `harness-parity`.
- Existing pull requests lose both labels; there is no longer a label marking agent provenance.
- Spec 001's item 6 and its verification line naming `human-approval` describe the past state, not the current one.

## Positions

- **Keep `agent-authored` as an informational provenance label.** Rejected by the owner: both labels are deleted.
- **Annotate spec 001 as superseded.** Rejected: specs record approved work; this decision carries the supersession.

## Errata
