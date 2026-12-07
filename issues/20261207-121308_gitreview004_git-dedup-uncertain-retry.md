# Prevent automatic re-execution of uncertain Git writes in the dedup gate

## Priority
High

## Summary
Git write tools declare `retry_policy` `same_logical_call_only`, which the dedup gate treats as retryable, so an interrupted Git write can be reacquired and re-executed on the same idempotency key, and a retryable tool still runs when the durable store is unavailable. Make uncertain Git writes non-retryable until reconciliation proves they did not apply. Fourth of seven Issues from the Git MCP review note.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6`.

- `Explicit in code`: in `scripts/mcp_servers/git/git_tools.py` the write tools `git_add`, `git_commit`, `git_checkout`, `git_pull` and `git_push` all declare `retry_policy` `same_logical_call_only` with `reconciliation_policy` `local_state`; `scripts/shared/tool_metadata.py` lists `same_logical_call_only` among the retryable policies.
- `Explicit in code`: `scripts/mcp_servers/dispatch.py` resolves `retryable` from the declared policy and passes it to `scripts/mcp_servers/dedup_gate.py`, which allows interrupted-recovery reacquisition for a retryable tool when a row needs reconciliation, and which lets a retryable tool proceed with an audited fallback when the durable store is unavailable (non-retryable tools fail closed). The gate "never reads the tool-policy map", so `reconciliation_policy` is not consulted.
- `Explicit in code`: a member of `NO_AUTO_RETRY_OUTCOMES` (`outcome_unknown`, `applied_audit_failed`) is already refused for every retry class and routed to reconciliation; the remaining gap is the interrupted and store-error paths and an outcome wrongly recorded as `confirmed_not_applied` (issues/20261207-121306_gitreview002_git-write-outcome-evidence.md).
- The audit intent-before-dispatch work (frozen plan, executed in part) also touches `scripts/mcp_servers/dedup_gate.py` and `scripts/mcp_servers/dispatch.py`; this Issue is a different change in the same files.

## Problem
A push, pull, commit, checkout or add that may already have changed state can be re-run automatically after a lease expiry or while the dedup store is down.

## Reason for Change
Only operation-specific reconciliation can show that a Git write did not land; lease expiry alone cannot. It is High because it can duplicate or repeat repository mutation.

## Implementation Intent
- Make uncertain Git writes non-retryable by default: align the declared policy with the behavior (a declared policy the gate cannot honor for Git is a defect), and allow another attempt only after reconciliation proves `confirmed_not_applied`.
- Do not dispatch a Git write after `outcome_unknown` or an interrupted attempt because its generic policy is retryable, and do not let the storeless fallback weaken this.
- Keep completed replay only when the execution snapshot matches and the stored evidence is complete; store the structured outcome or a secure reference where formatted output is not enough for reconciliation.

## Target Files or Areas
- `scripts/mcp_servers/git/git_tools.py` (declared policies), `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`
- `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_ledger.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/write_outcome.py` only if the design needs them
- Dedup, dispatch, retry, lease and Git integration tests

## Required Changes
- Decide and apply the retry policy for each Git write tool so that dedup and metadata agree, and add a metadata validation test for it.
- Refuse reacquisition of an interrupted Git write and the store-error fallback for Git writes until reconciliation evidence exists.
- Add tests for expired leases, interrupted attempts, attempt-cap exhaustion, snapshot mismatch, truncated results and degraded store mode, for commit, checkout, pull and push.

## Constraints
- Schema changes to the dedup store follow `rules/persisted-schema-change.md`; preserve idempotency-key requirements and snapshot-matched replay; do not weaken the fail-closed behavior of other tools.

## Acceptance Criteria
- An uncertain Git write is never re-executed automatically; lease expiry alone never authorizes a retry.
- Only a proof of `confirmed_not_applied` can authorize a new attempt.
- Git retry metadata and dedup behavior agree; the storeless fallback does not weaken fail-closed behavior.
- Tests cover commit, checkout, pull and push uncertainty.

## Testing Expectations
- The dedup and dispatch tests listed above plus the metadata validation test; full validation per `rules/toolchain.md`.

## Documentation Impact
Yes: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (retry classes) and `docs/22_mcp/mcp_04_05_git.md`. Describe which Git writes are retryable and why.

## Out of Scope
- Outcome attribution (issues/20261207-121306_gitreview002_git-write-outcome-evidence.md), push reconciliation (issues/20261207-121307_gitreview003_git-push-timeout-reconcile.md), other servers' retry policies.

## Dependencies
- Depends on issues/20261207-121306_gitreview002_git-write-outcome-evidence.md. Overlap with the frozen audit intent-before-dispatch plan on `scripts/mcp_servers/dedup_gate.py` and `scripts/mcp_servers/dispatch.py`: re-read both files before editing.

## Unresolved Questions
- 不明: the policy value to declare (`never`, or `reconcile_then_retry` with a real reconciler); the review note asks to confirm the Git retry-policy metadata and the files it listed as missing now exist and were read.
- `Needs confirmation`: whether an existing reconciler can prove `confirmed_not_applied` for each Git tool.

## AI Implementation Instruction
- Do not change retry behavior of non-Git tools; stop and report if a reconciler for a tool does not exist.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121308
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/mcp_dedup_claim.py`
