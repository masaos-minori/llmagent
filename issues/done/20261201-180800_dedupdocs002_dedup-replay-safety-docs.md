# docs(dedup): rewrite the dedup store as a current-state spec with explicit replay safety

## Priority
High

## Summary
Rewrite `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` as a self-contained current-state specification whose replay and re-execution rules are safe and explicit, and whose retention and legal-hold boundaries state exactly what is protected. Documentation only, unless implementation evidence must be inspected before wording is final. This issue bundles components 2 (replay safety), 2B (history removal and restructure), and 2C (retention and legal-hold boundaries) of the source memo.

## Background
Evidence (Confirmed, 2026-12-01, from `memo-issue.md` and repository reads):
- The document states at lines 106 and 133 that `call_attempt_history` rows are deleted by `recorded_epoch` past the retention cutoff, independently of the parent row's state, and at lines 252-288 that rows in `legal_hold_states` are excluded from retention purge. The legal-hold exclusion applies to parent state rows, not to attempt history; the wording can be read as full evidence preservation.
- The memo reports that the Replay Decision Table collapses `same_logical_call_only`, `reconcile_then_retry`, local-state reconciliation, and external-state reconciliation into a generic `retryable` class, and that it allows continued dispatch after the attempt limit and when the store is unavailable. This was not re-verified against `dedup_gate.py` and `dispatch.py` in this session.
- The memo reports that the document carries issue names, plan and owner-decision identifiers (`U-*`, `D-*`), change dates, a retired `execution_snapshots` table, old hash derivations, a version-one to version-two schema narrative, module-split history, `new` annotations, and fixed source line numbers. The `(new)` annotation at line 270 was confirmed.

## Problem
- Replay, transport retry, handler re-execution, and degraded store behavior are mixed, so a reader cannot tell when a handler runs again and what evidence makes that safe. A ledger transition from `pending` to `interrupted` does not prove an external operation was not applied; documenting it as reconciliation can authorize unsafe re-execution of Git writes, file deletion, or API writes.
- Implementation history makes the current contract hard to identify and drifts as code moves.
- The legal-hold text can be read as protecting attempt history, which the current implementation does not do.

## Reason for Change
The replay table is safety-critical: wrong text can lead an implementer or operator to re-execute a side-effecting call. Fixing the safety contract first, then the structure, then the retention boundary, keeps one coherent rewrite of one file. Timing: this follows the routing-authority issue because it reuses its metadata terminology.

## Implementation Intent
- Treat replay and re-execution as separate decisions governed by retry policy, reconciliation policy, execution evidence, and write outcome. Replace the generic `retryable` column with explicit `retry_policy` and `reconciliation_policy` conditions; keep `dedup_state`, error code, and write outcome as separate columns or fields; split stored-result replay and new handler execution into separate rows.
- Define precisely what `reconcile_execution()` proves (ledger state only) and keep it distinct from business-operation reconciliation. State that `outcome_unknown` prohibits automatic re-execution. Remove or restrict dispatch after dedup-store failure and after the attempt limit unless current implementation evidence and approved policy prove it safe for a specific tool class.
- Restructure as: purpose and ownership; `mcp_dedup.sqlite`; store identity; configuration; acquisition and owner lease; terminal states and replay; reconciliation; result storage and redaction; retention and legal holds; capacity metrics; `workflow.sqlite.tool_call_state`; execution snapshot; recovery (present tense); verification references. Write current facts directly, for example that execution snapshot data is a component map with no dedicated table, that the idempotency key is the caller-supplied logical call ID and is not derived from arguments, and that the canonical schema uses `PRAGMA user_version = 2` (confirm each against code first).
- State that the legal hold protects matching parent state rows, that attempt history follows its own timestamp-based rule, and that preserving it under legal hold needs a separate approved design change. Keep the preview and dry-run rule (no replayable state).

## Target Files or Areas
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
- Operator-facing retention documentation that repeats the legal-hold statement (locate by search; `Unknown` until found)
- Read-only evidence: `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_call_state_contract.py`, `scripts/shared/write_outcome.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, `scripts/agent/tool_call_identity.py`, the Git, File, and GitHub reconciliation implementations, the canonical dedup DDL and public facade, the operator recovery implementation, the `workflow.sqlite.tool_call_state` DDL, execution-snapshot code and tests, `purge_expired()`, dedup integration tests, and `docs/41_db/db_08_active_databases.md`

## Required Changes
- Rewrite the Replay Decision Table and its surrounding text per Implementation Intent, matching dispatcher and dedup-gate behavior.
- Document `same_logical_call_only` and `reconcile_then_retry` as distinct, local-state and external-state reconciliation as distinct, and `outcome_unknown` as non-retryable.
- Reassess and document behavior after maximum attempts are exhausted from current code, not from the memo.
- Reorganize the document into the structure above; remove historical issue and plan names, owner-decision and `U-*` / `D-*` identifiers, change dates, `new` annotations, obsolete hash approaches, retired-table history (no retired table as a heading), old schema-version narratives, module-split history, fixed line-number references (use file and symbol references), and comparisons with previous implementations. Keep active schema versions, current state codes, and stable error codes.
- Rewrite the retention and legal-hold section per Implementation Intent so it matches `purge_expired()`, and apply the same statement to operator-facing retention text; remove owner-decision and plan identifiers from the explanation.

## Constraints
- No code or schema change; document the behavior the code has, and when code and a safe policy diverge, record the gap per `rules/coding.md` "Current behavior classification" (implementation fix required means a separate issue) instead of documenting unsafe behavior as intended.
- Do not invent approvals, safety evidence, or verification results.
- Preserve front matter, generated guard blocks, and cross-document anchors other documents link to (check inbound links before renaming a heading).
- Coordinate wording of the `mcp_dedup.sqlite` classification and store count with the open DB responsibility-model issue below.

## Acceptance Criteria
- No side-effecting handler is documented as executing after store failure without approved safety evidence.
- `same_logical_call_only` and `reconcile_then_retry` are distinct; ledger reconciliation and operation reconciliation are distinct; `outcome_unknown` is non-retryable; stored replay is not confused with new handler execution.
- The decision table matches dispatcher and dedup-gate behavior, and the retention section matches `purge_expired()`.
- The protected table and row scope for legal holds is explicit, attempt-history deletion behavior is explicit, and no wording implies full evidentiary preservation.
- The document is understandable without historical issue or plan context; no retired table is a primary heading; recovery is in present tense; no fixed line numbers or implementation-history narrative remain.
- Current schema versions and state codes remain documented.

## Testing Expectations
Not required for behavior (documentation only). Run:
- `uv run python tools/check_docs_consistency.py --domain db` and `uv run python tools/check_docs_content_policy.py`.
- `uv run python tools/run_validation_gates.py` for the changed files.
- Read the dedup integration tests and `purge_expired()` tests as evidence for the decision table and retention section; record any behavior without test coverage through the project's verification-gap mechanism rather than presenting it as verified.

## Documentation Impact
This issue is the documentation change: replay and re-execution rules, reconciliation scope, store-failure behavior, retention and legal-hold boundary, recovery, and Known Issues or Needs Confirmation items for any behavior that is safe only with evidence not yet available.

## Out of Scope
- Changing dispatcher, dedup-gate, reconciliation, or purge behavior, or preserving attempt history under legal hold (needs a separate approved design change).
- Routing-authority and health documentation (other issues).
- Global Markdown and link cleanup beyond this file (the final cleanup issue).

## Dependencies
- Depends on `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md` for metadata terminology; do the safety rewrite first, then the restructure, then the retention section.
- Sibling: `issues/20261201-173301_dbdocs001_db-canonical-responsibility-model.md` may edit the `mcp_dedup.sqlite` classification line in the same file; re-read the file before editing and keep the wording consistent.
- Blocks the final cleanup issue.

## Unresolved Questions
- 不明: current dispatcher and dedup-gate behavior for store failure, attempt-limit exhaustion, and `outcome_unknown`; read the Additional evidence files before writing the table.
- 不明: whether an approved policy proves degraded dispatch safe for any specific tool class; if not, remove it.
- Assumption: the memo's component dependencies refer to the sub-parts of this issue (safety rewrite, then restructure, then retention) because the memo's cross-reference numbers do not match its own issue list.

## AI Implementation Instruction
- Edit only the target document and operator retention text; do not change code.
- Verify each claim against the named source before writing it; stop and report if code contradicts the memo.
- Do not hand-edit generated sections; avoid fixed line numbers; keep identifiers in code formatting.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-180800
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/41_db/db_08_active_databases.md`
