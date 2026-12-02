# Implementation Procedure: docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md

## Goal
- Rewrite the file as a self-contained current-state specification with explicit replay, re-execution, retention, and legal-hold rules matching the code (`REQ-001`: explicit policy conditions in the decision table; `REQ-004`: current-state structure; `REQ-005`: retention match). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md` on this file: sequencing dependency — the editorial plan runs after this Plan is implemented and must not reverse the wording recorded here; its retired-table-section exemption stays in that plan's scope.
- The Step 2 line drift on the `(new)` annotations is confirmed at `:275` and `:281`, not `:270` as the issue stated; the claim itself holds.
- No inbound heading anchors to this file exist (Plan Assumption, re-verified 2026-12-02); heading restructure is safe. Re-check before renaming any heading (`REQ-006`).
- `UNK-01`: no approved policy proves degraded dispatch safe for any tool class; the rewrite states only what the code does plus the safety boundary, and flags the gap per `rules/coding.md` "Current behavior" classification.

## Design decisions
- Replay and re-execution are stated as separate decisions governed by `retry_policy`, `reconciliation_policy`, execution evidence, and write outcome, with `dedup_state`, error code, and write outcome kept as separate columns (`REQ-001`).
- `reconcile_execution()` is documented as proving ledger state only (the audited `pending -> interrupted` transition plus a history entry); a ledger transition does not prove an external operation was not applied (`REQ-002`).

## Alternatives considered
N/A: the rewrite structure is fixed by the Plan's Implementation Intent; no alternative structure.

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Procedure
- Rewrite the Replay Decision Table and surrounding text with explicit `retry_policy` and `reconciliation_policy` conditions; split stored-result replay rows from new handler execution rows (step 1).
- Reorganize into the current-state structure named in the Implementation Intent and remove all historical identifiers, annotations, line numbers, and narratives (step 2).
- Rewrite the retention and legal-hold section to match `purge_expired()` (step 3).

### Method
- Match every documented decision branch against `scripts/mcp_servers/dedup_gate.py` (`outcome_unknown` branch: post-cap audited degraded dispatch for declared-retryable tools, refusal otherwise) and `scripts/mcp_servers/dispatch.py` (`_degraded_decision`: degraded marker for retryable tools, fail closed for non-retryable; `_purge_once`) — re-verified 2026-12-02.
- Retention wording from `scripts/shared/mcp_dedup_ledger.py` (`purge_expired`): the hold protects matching parent state rows; `call_attempt_history` entries are deleted by `recorded_epoch` past the cutoff with no hold clause. Preserving history under legal hold needs a separate approved design change (`REQ-005`).
- Read the Reference Files before writing each claim and stop and report if code contradicts the claim (Plan per-step constraint).

### Details
- Remove `U-*` / `D-*` identifiers, issue and plan names, change dates, `(new)` annotations, hash-derivation narratives, retired-table headings, the version-one to version-two narrative, module-split history, and fixed line numbers; use file and symbol references (`REQ-004`).
- Keep active schema versions (`PRAGMA user_version = 2` in `scripts/shared/mcp_dedup.py`), current state codes, and stable error codes; `RETRYABLE_TOOLS` is stated as reference data only with the declared `retry_policy` as the sole authority.
- Keep the preview and dry-run rule (no replayable state) and the store-identity classification vocabulary (`legacy_or_unverified`, `schema_mismatch`).
- Record behavior without test coverage through the project's verification-gap mechanism rather than presenting it as verified (`REQ-007`); coverage evidence is `tests/shared/test_mcp_dedup.py` and `tests/mcp_servers/test_mcp_dispatch_concurrency.py`.

## Compatibility considerations
- Keep wording consistent with `docs/41_db/db_08_active_databases.md`'s store classification (re-read before editing, Plan Risk).
- The operator-facing legal-hold docs (`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`) were confirmed accurate; the rewrite must not contradict them and does not modify them.

## Security considerations
- The decision table is safety-critical: no side-effecting handler may be documented as executing after store failure without approved safety evidence (AC-001).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass on the changed file (REQ-007, AC-007).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py` (`rules/tool-gates.md` docs rows).
- Re-check inbound anchors after the heading restructure (step 4); record any verification gap.

## Completion criteria
- Every documented branch matches the shipped code path (AC-003); the legal-hold row scope and the attempt-history rule are explicit with no wording implying full evidentiary preservation (AC-004).
- The document reads without historical context, with no retired-table primary heading, present-tense recovery, no fixed line numbers, and current versions retained (AC-005).
- Front matter, generated guard blocks, and anchors are preserved (AC-006); all validation commands pass (AC-007).

## Out of Scope
- Any behavior change to dispatcher, dedup gate, reconciliation, or purge; preserving attempt history under legal hold.
- Routing-authority and health documentation; global Markdown cleanup (`editdocs004`).
- The operator-facing retention docs listed in Assumptions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-161000 | 20261202-164500 | All claims verified against current source (no corrections needed); doc rewritten to current-state structure; historical identifiers removed. Front matter and keywords preserved. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No behavior tests (documentation only); verification gap recorded instead |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | 20261202-164500 | 20261202-165500 | run_validation_gates.py pass; check_docs_structure.py, check_docs_quality.py, check_docs_consistency.py --domain db, check_docs_content_policy.py pass; no inbound heading anchors to this file (links are file-level only). Size 29180 B < 32768 B. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation change |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` to `REQ-007` (decision table, reconciliation proof, attempt limit, structure, retention, preservation, gates)
- **Source issue**: `issues/20261201-180800_dedupdocs002_dedup-replay-safety-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-115438_dedupdocs002_dedup-replay-safety-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-154236
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
