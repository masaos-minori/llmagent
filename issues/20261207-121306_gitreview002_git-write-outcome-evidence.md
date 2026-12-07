# Stop attributing every Git postcondition failure to confirmed_not_applied and remove the fail-open postcondition paths

## Priority
High

## Summary
Stage 7 of the Git write pipeline maps every postcondition failure to `confirmed_not_applied`, which is treated as safe to retry, and the postcondition helpers pass when no repository handle is available. Make outcome attribution follow the evidence and make missing evidence a failure. Second of seven Issues from the Git MCP review note; the review note's proposed new outcome names conflict with a recorded owner decision (see Unresolved Questions).

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6`.

- `Explicit in code`: `scripts/mcp_servers/git/write_protection_pipeline.py` passes `outcome=CONFIRMED_NOT_APPLIED` for every Stage 7 rejection; `scripts/shared/write_outcome.py` keeps `confirmed_not_applied` out of `NO_AUTO_RETRY_OUTCOMES` (`{outcome_unknown, applied_audit_failed}`), so such a write is retryable. A commit with a wrong author, a pull that left unmerged entries and a checkout on a different branch all fail Stage 7 after the write ran.
- `Explicit in code`: `RepositoryState.verify_postcondition` in `scripts/mcp_servers/git/repository_state.py` returns `(True, "")` when `post_state._repo` is `None` (its docstring says the snapshot "was closed ... as the `git_pull` branch has always done"), and `_remote_ref_matches` in `scripts/mcp_servers/git/format_output.py` returns `True` for a snapshot with no handle. Tests in `tests/mcp_servers/git/test_git_write_postconditions.py` assert closed-handle snapshots (`_repo is None`).
- `Explicit in code`: the structured write-outcome exception `WriteOutcomeError` is defined in `scripts/mcp_servers/git/git_service.py` and caught in `scripts/mcp_servers/git/git_server.py`.
- Corrected against the review note: the spelling is `confirmed_not_applied` (decided 2026-12-04), not `confirmed-not-applied`.
- Corrected against the review note: the owner decided on 2026-12-04 (plan for the audit intent-before-dispatch work, Unknown UNK-02, closed) that no new write outcome is approved: `partially_applied`, `applied_postcondition_failed` and `termination_unconfirmed` were considered and are out, and `NO_AUTO_RETRY_OUTCOMES` stays `{outcome_unknown, applied_audit_failed}`. The review note asks for exactly those names plus `applied`.
- `Documentation only`: `docs/22_mcp/mcp_04_05_git.md` already states that a Stage 7 failure does not show the write was not applied, so the document is ahead of the code.
- The earlier Issue on Git postconditions (`issues/done/20261119-140515_mcpai008_git-postcondition-lifecycle.md`) fixed the pre- and post-state snapshots; the unconditional mapping and the fail-open paths remain.

## Problem
A write that landed (a created commit, a conflicted pull) can be reported as not applied and so be retried, and a missing repository handle is read as success.

## Reason for Change
Retry safety depends on whether a write can already have landed: the current mapping can authorize a duplicate or repeated mutation. It is High because it concerns data integrity of repository writes.

## Implementation Intent
- Attribute the outcome from observed evidence: `confirmed_not_applied` only when the evidence proves the state is unchanged (for example HEAD equals the pre-state for a commit); otherwise the conservative existing value `outcome_unknown`, which is already non-retryable.
- Treat a missing or closed repository handle as a failure with a distinct condition (`postcondition_unverifiable`, code name defined by issues/20261207-121310_gitreview006_git-policy-config-contract.md), never as success, and distinct from a mismatched postcondition.
- Carry the facts a postcondition needs in the pre- and post-operation snapshots rather than depending on a live handle; define the required evidence per tool (add, commit, checkout, pull, push).
- Do not add write outcomes unless the owner reverses the 2026-12-04 decision.

## Target Files or Areas
- `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/errors.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/git_server.py`
- `scripts/shared/write_outcome.py` only if the owner approves new outcomes
- Git postcondition, outcome and audit tests under `tests/mcp_servers/git/`

## Required Changes
- Replace the unconditional Stage 7 mapping with evidence-based attribution within the existing vocabulary.
- Remove every `repo is None` success path in `verify_postcondition` and `_remote_ref_matches`; introduce a failure for unverifiable evidence and keep it distinct from a mismatch.
- Define the immutable evidence set per tool and carry it in the snapshots.
- Move `WriteOutcomeError` (or its replacement) to one module that the formatter, pipeline, server and reconciliation code share.
- Replace permissive test doubles with fixtures that give explicit facts, and cover each attribution rule with concrete repository evidence.

## Constraints
- The audit event contract and `ERROR_CODES` do not change; the write-outcome vocabulary keeps its three members unless the owner decides otherwise.
- Preserve allowlists, read-only mode, protected-branch enforcement, authentication, serialization, idempotency and redaction.

## Acceptance Criteria
- A created commit or a conflicted pull is never reported as `confirmed_not_applied`.
- Stage 7 failure is not mapped to one outcome unconditionally.
- Missing repository evidence never produces success; unverifiable and mismatched postconditions are distinguishable.
- Audit, client response and dedup reconciliation carry the same outcome value.
- Tests cover each attribution rule with concrete repository evidence.

## Testing Expectations
- Create a commit and force an author-policy mismatch; create a partial pull conflict in a dedicated fixture; remove or close the handle before postcondition evaluation; verify outcome, retry policy and audit classification for each.
- Full validation per `rules/toolchain.md`.

## Documentation Impact
Yes: `docs/22_mcp/mcp_04_05_git.md` (Stage 7 and outcomes) and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` if the outcome table changes. Describe the evidence-based rules.

## Out of Scope
- Push and timeout reconciliation (issues/20261207-121307_gitreview003_git-push-timeout-reconcile.md), dedup retry changes (issues/20261207-121308_gitreview004_git-dedup-uncertain-retry.md).

## Dependencies
- Blocks issues/20261207-121307_gitreview003_git-push-timeout-reconcile.md, issues/20261207-121308_gitreview004_git-dedup-uncertain-retry.md and issues/20261207-121309_gitreview005_git-audit-exactly-once.md; the code names for unverifiable and mismatched conditions come from issues/20261207-121310_gitreview006_git-policy-config-contract.md.

## Unresolved Questions
- 不明: whether the owner reverses the 2026-12-04 decision and approves the review note's four new outcomes (`applied`, `applied_postcondition_failed`, `partially_applied`, `termination_unconfirmed`). Recommended: not now; the existing `outcome_unknown` closes the retry hazard without a vocabulary change, and new members can follow once an evidence set exists.
- `Needs confirmation`: where the shared exception should live (Git domain module or shared module).

## AI Implementation Instruction
- Do not add a write outcome or change `NO_AUTO_RETRY_OUTCOMES` without the owner's decision.
- Stop and report if a postcondition cannot be decided from captured facts.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121306
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/errors.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/git_server.py`
