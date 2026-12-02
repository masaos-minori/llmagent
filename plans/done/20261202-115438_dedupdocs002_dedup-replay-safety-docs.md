# Plan: Dedup store document rewrite — explicit replay safety and current-state structure

## Goal
- Rewrite `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` as a self-contained current-state specification whose replay, re-execution, retention, and legal-hold rules are explicit and match the code, with no implementation-history narrative. Documentation only.

## Priority
High

## Scope
- **In-Scope**:
  - Rewrite the Replay Decision Table and its surrounding text in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` with explicit `retry_policy` and `reconciliation_policy` conditions.
  - Restructure the document into the current-state structure named in the Implementation Intent and remove the historical narrative.
  - Rewrite the retention and legal-hold section so it matches `purge_expired()`.
- **Out-of-Scope**:
  - Any change to dispatcher, dedup-gate, reconciliation, or purge behavior.
  - Preserving attempt history under legal hold (needs a separate approved design change).
  - Routing-authority and health documentation (other issues).
  - Global Markdown and link cleanup beyond this file (the final cleanup issue, id `editdocs004`).
  - Modifying the operator-facing retention documentation: the Step 2 search found it (`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`) and confirmed it already states the legal-hold rule accurately; no modification is required.
- **Dependencies**: the metadata-terminology dependency on the routing-authority issue is closed — that issue is archived and its Plan is `Frozen`, so its terminology is available; this Plan blocks the final cleanup issue, id `editdocs004`, which must run after this Plan.
  - **Depends on**: N/A: none

## Background
The source memo bundles components 2 (replay safety), 2B (history removal and restructure), and 2C (retention and legal-hold boundaries) for one file. Step 2 verified the memo's claims against current source:

- The document states the state-independent `call_attempt_history` deletion rule at `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:106-110` and `:133-138`, and the legal-hold exclusion at `:252-279`. The exclusion applies to parent state rows only; `purge_expired()` (`scripts/shared/mcp_dedup_ledger.py`, `purge_expired`) deletes history entries by `recorded_epoch` with no hold clause — the Issue's concern is that the wording can be read as full evidentiary preservation, which the rewrite must remove. The `(new)` annotations exist at `:275` and `:281`, not line 270 as the Issue stated (minor line drift; the claim itself is confirmed).
- The Replay Decision Table (`:218-232`) uses a generic tool `retryable` class. Step 2 re-verified against `scripts/mcp_servers/dedup_gate.py` and `scripts/mcp_servers/dispatch.py`: the table does not contradict the code. Attempt-cap `outcome_unknown` dispatches degraded for tools whose declared `retry_policy` is retryable (`scripts/mcp_servers/dedup_gate.py:262-290`), and store failure dispatches degraded for retryable tools and fails closed for non-retryable tools (`scripts/mcp_servers/dispatch.py:256-322`). The defect is wording granularity, not code drift.
- The document carries `U-*` / `D-*` owner-decision identifiers, plan and issue names, `(new)` annotations, fixed line numbers (`:253`, `:262`), and a version-one to version-two narrative (`:304-311`).
- Confirmed as stated in the current document: `PRAGMA user_version = 2` (`scripts/shared/mcp_dedup.py:12`), the caller-supplied logical call id with no derivation from arguments, and the execution snapshot as a component map with no dedicated table (`scripts/shared/execution_snapshot.py`). `RETRYABLE_TOOLS` is reference data only, drift-checked in `tests/shared/test_tool_constants.py` (`test_...` drift detection), and the declared `retry_policy` is the sole authority (`scripts/shared/tool_metadata.py`, `retry_policy_is_retryable`).

## Problem
- Replay, transport retry, handler re-execution, and degraded store behavior are mixed in one generic `retryable` class, so a reader cannot tell when a handler runs again and what evidence makes that safe. A `pending -> interrupted` ledger transition does not prove an external operation was not applied, so documenting it as reconciliation can authorize unsafe re-execution of Git writes, file deletion, or API writes.
- Implementation history makes the current contract hard to identify and drifts as code moves.
- The legal-hold text can be read as protecting attempt history, which `purge_expired()` does not do.

## Reason for Change
The replay table is safety-critical: wrong text can lead an implementer or operator to re-execute a side-effecting call. The safety contract is fixed first, then the structure, then the retention boundary, as one coherent rewrite of one file.

## Implementation Intent
Treat replay and re-execution as separate decisions governed by retry policy, reconciliation policy, execution evidence, and write outcome. Replace the generic `retryable` column with explicit `retry_policy` and `reconciliation_policy` conditions; keep `dedup_state`, error code, and write outcome as separate columns; split stored-result replay and new handler execution into separate rows. Define precisely what `reconcile_execution()` proves (ledger state only) and keep it distinct from business-operation reconciliation. State that `outcome_unknown` prohibits stored-result replay, and that post-cap and store-failure dispatch is the current audited behavior only for tools whose declared `retry_policy` is retryable. Restructure as: purpose and ownership; `mcp_dedup.sqlite`; store identity; configuration; acquisition and owner lease; terminal states and replay; reconciliation; result storage and redaction; retention and legal holds; capacity metrics; `workflow.sqlite.tool_call_state`; execution snapshot; recovery (present tense); verification references. Write current facts directly. State that the legal hold protects matching parent state rows and that attempt history follows its own timestamp-based rule. Keep the preview and dry-run rule (no replayable state).

## Requirements
- `REQ-001`: In the Replay Decision Table, replace the generic `retryable`/`non_retryable` class with the declared `retry_policy` condition, keep `dedup_state`, error code, and write outcome as separate columns, and split stored-result replay rows from new handler execution rows.
- `REQ-002`: State that `reconcile_execution()` proves ledger state only (the audited `pending -> interrupted` transition plus a history entry), distinct from business-operation reconciliation, and that `outcome_unknown` prohibits stored-result replay; document post-cap and store-failure dispatch as it exists in the code, restricted to tools whose declared `retry_policy` is retryable, with the safety boundary stated (a ledger transition does not prove an external operation was not applied).
- `REQ-003`: Document attempt-limit exhaustion from the current code, not from the memo: `retry_policy` retryable tools reach audited degraded dispatch; non-retryable tools are refused (`scripts/mcp_servers/dedup_gate.py`, `outcome_unknown` branch).
- `REQ-004`: Reorganize the document into the structure named in the Implementation Intent; remove issue and plan names, owner-decision and `U-*` / `D-*` identifiers, change dates, `(new)` annotations, obsolete hash-derivation narratives, retired-table headings, the version-one to version-two narrative, module-split history, and fixed line-number references (use file and symbol references); keep active schema versions, current state codes, and stable error codes.
- `REQ-005`: Rewrite the retention and legal-hold section so it matches `purge_expired()`: the hold protects matching parent state rows; `call_attempt_history` follows its own `recorded_epoch` rule; preserving it under legal hold needs a separate approved design change; keep the preview and dry-run rule; remove owner-decision and plan identifiers from the explanation.
- `REQ-006`: Preserve front matter, generated guard blocks, and cross-document anchors; no inbound heading anchors to this file exist (checked in Step 2), so heading restructure is safe.
- `REQ-007`: Run the documentation gates on the changed file and record any behavior without test coverage through the project's verification-gap mechanism rather than presenting it as verified.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`, `tools/check_plan_target_overlaps.py --plan`; every row is `Verified`).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify (full rewrite to current-state structure) | Generic retry class in the decision table, legal-hold wording readable as full preservation, `U-*`/`D-*` and plan identifiers, `(new)` annotations, fixed line numbers, and historical narrative | REQ-001 to REQ-006; AC-001 to AC-006 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:106-110`, `:133-138`, `:218-232`, `:252-279`, `:304-311` (checked in Step 2) | `tests/shared/test_mcp_dedup.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup_ledger.py` | `purge_expired()` behavior and the legal-hold SQL scope (parent rows only); `reconcile_execution()` audited transition | REQ-002, REQ-005 |
| `scripts/mcp_servers/dedup_gate.py` | `outcome_unknown` branch: post-cap degraded dispatch for declared-retryable tools, refusal otherwise | REQ-001, REQ-003 |
| `scripts/mcp_servers/dispatch.py` | Store-failure behavior: degraded marker for retryable tools, fail-closed for non-retryable; `_purge_once` | REQ-001, REQ-003 |
| `scripts/shared/mcp_dedup_claim.py` | Acquisition statuses and the attempt-cap check the decision table must match | REQ-001 |
| `scripts/shared/mcp_call_state_contract.py` | `DispatchResult` fields the audit-tag column reports | REQ-001 |
| `scripts/shared/write_outcome.py` | Write-outcome vocabulary the rewrite keeps as a separate column concept | REQ-001 |
| `scripts/shared/tool_metadata.py` | `RetryPolicy` values and `retry_policy_is_retryable()` as the sole retry authority | REQ-001 |
| `scripts/shared/mcp_dedup_config.py` | `[dedup]` config keys and `legal_hold_states` validation the configuration section restates | REQ-004, REQ-005 |
| `scripts/shared/mcp_dedup.py` | `PRAGMA user_version = 2` stamp, identity classes, public facade | REQ-004 |
| `scripts/shared/mcp_dedup_schema.py` | Canonical DDL the rewrite cites without fixed line numbers | REQ-004 |
| `scripts/shared/execution_snapshot.py` | Component-map snapshot with no dedicated table | REQ-004 |
| `scripts/agent/tool_call_identity.py` | Caller-supplied logical call id, no derivation from arguments | REQ-004 |
| `scripts/agent/tool_runner.py` | `_logical_call_id()` pass-through the idempotency section cites | REQ-004 |
| `docs/41_db/db_08_active_databases.md` | Store inventory and classification the rewrite must stay consistent with | REQ-004 |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Operator-facing legal-hold wording, verified accurate; read to confirm no change is needed | REQ-005, REQ-007 |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Operator-facing legal-hold wording, verified accurate; read to confirm no change is needed | REQ-005, REQ-007 |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Operator-facing legal-hold wording, verified accurate; read to confirm no change is needed | REQ-005, REQ-007 |
| `tests/shared/test_mcp_dedup.py` | Test coverage for the decision-table branches; uncovered behavior is recorded as a verification gap | REQ-007 |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Exactly-once execution and lease-conflict coverage | REQ-007 |

## Acceptance Criteria
- `AC-001` (REQ-001): no side-effecting handler is documented as executing after store failure without approved safety evidence; `same_logical_call_only` and `reconcile_then_retry` are distinct, local-state and external-state reconciliation are distinct, stored replay is not confused with new handler execution.
- `AC-002` (REQ-002): `outcome_unknown` is stated as prohibiting stored-result replay, and post-cap dispatch is documented as the code's audited degraded path for declared-retryable tools only; the text does not present reconciliation as proof that an external operation was not applied. Corrected understanding recorded in Step 2: the Issue's "`outcome_unknown` is non-retryable" wording conflicts with the code for declared-retryable tools; the Plan states the code-verified behavior (non-replayable; degraded dispatch allowed only for the declared retryable class) instead of the Issue's original wording.
- `AC-003` (REQ-003): the decision table matches `scripts/mcp_servers/dedup_gate.py` and `scripts/mcp_servers/dispatch.py`, and the retention section matches `purge_expired()`.
- `AC-004` (REQ-004): the protected table and row scope for legal holds is explicit, attempt-history deletion behavior is explicit, and no wording implies full evidentiary preservation.
- `AC-005` (REQ-004): the document is understandable without historical issue or plan context; no retired table is a primary heading; recovery is in present tense; no fixed line numbers or implementation-history narrative remain; current schema versions and state codes remain documented.
- `AC-006` (REQ-006): front matter, generated guard blocks, and cross-document anchors are preserved.
- `AC-007` (REQ-007): `tools/check_docs_consistency.py --domain db` and `tools/check_docs_content_policy.py` pass, and `tools/run_validation_gates.py` reports `Pass` for the changed file.

## Tests
- No behavior tests (documentation only, REQ-007).
- Read `tests/shared/test_mcp_dedup.py` and the `purge_expired()` tests as evidence for the decision table and retention section; record behavior without test coverage through the verification-gap mechanism rather than presenting it as verified.
- Documentation consistency checks per `AC-007`.

## Documentation Impact
This Plan is itself the documentation change: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (the db-domain dedup document named by `docs/00_index.md`'s task mapping) is rewritten as a current-state spec, including Known Issues or Needs Confirmation items for behavior that is safe only with evidence not yet available (REQ-002).

## Assumptions
- The memo's component cross-reference numbers refer to the sub-parts of this issue (safety rewrite, then restructure, then retention), per the Issue's stated assumption.
- `docs/41_db/db_08_active_databases.md` and `config/` are not modification targets; the db classification wording is already settled because the sibling db-responsibility issue is archived.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an approved policy proves degraded dispatch safe for any specific tool class | No approval record in the repository | Record the code behavior plus the safety boundary; if no approved policy exists, the rewrite states only what the code does and flags the gap per `rules/coding.md` "Documentation notes — 'Current behavior' classification" (implementation fix required means a separate issue) | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low (documentation only; inbound links are file-level, no heading anchors found in Step 2) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
N/A: Path A; no architecture change. The only design constraint carried forward is the rewrite structure named in the Implementation Intent.

## Implementation steps

Per-step constraints from the Issue: edit only the target document; do not change code; verify each claim against the named source files before writing it and stop and report if code contradicts the memo; do not hand-edit generated sections; avoid fixed line numbers; keep identifiers in code formatting.

1. **Phase 1: Replay safety rewrite**
   - [ ] Rewrite the Replay Decision Table and surrounding text in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` per REQ-001, REQ-002, REQ-003, matching `scripts/mcp_servers/dedup_gate.py` and `scripts/mcp_servers/dispatch.py`; state what `reconcile_execution()` proves and that `outcome_unknown` prohibits stored replay.
2. **Phase 2: Current-state restructure**
   - [ ] Reorganize `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` into the structure in the Implementation Intent and remove all historical identifiers, annotations, line numbers, and narratives per REQ-004; preserve front matter, guard blocks, and anchors per REQ-006.
3. **Phase 3: Retention and legal-hold rewrite**
   - [ ] Rewrite the retention and legal-hold section of `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` per REQ-005 so it matches `purge_expired()`.
4. **Phase 4: Verification**
   - [ ] Run `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py` on the changed file per REQ-007; re-check inbound anchors after the heading restructure; record any verification gap.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Documentation consistency check | `uv run python tools/check_docs_consistency.py --domain db` | Pass (REQ-007) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Docs content policy | `uv run python tools/check_docs_content_policy.py` | Pass (REQ-007) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Path-keyed validation gates | `uv run python tools/run_validation_gates.py` | Pass (REQ-007) |
| Decision table wording | Evidence read against code | Read `scripts/mcp_servers/dedup_gate.py` (`outcome_unknown` branch) and `scripts/mcp_servers/dispatch.py` (`_degraded_decision`, `_acquire_dedup`) | Every documented branch matches the shipped code path (REQ-003) |
| Retention wording | Evidence read against code | Read `scripts/shared/mcp_dedup_ledger.py` (`purge_expired`) | Legal-hold scope stated as parent rows only; history rule explicit (REQ-005) |

## Risks
- **Risk**: the rewrite presents unsafe behavior as intended policy → **Mitigation**: document the behavior the code has and record the policy gap per `rules/coding.md` classification; a needed implementation fix is filed as a separate issue.
- **Risk**: heading restructure breaks inbound anchors → **Mitigation**: Step 2 confirmed no inbound heading-anchor links to this file; re-check before renaming any heading (REQ-006).
- **Risk**: wording drifts against the settled store classification in `docs/41_db/db_08_active_databases.md` → **Mitigation**: re-read `docs/41_db/db_08_active_databases.md` before editing and keep the wording consistent; the sibling classification issue is already archived.
- **Risk**: legal-hold wording re-read as full evidentiary preservation → **Mitigation**: state the protected row scope explicitly (REQ-004, AC-004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: replay safety rewrite of the decision table and surrounding text | In Progress | — | — | REQ-001, REQ-002, REQ-003 |
| 2 | Phase 2: current-state restructure and history removal | In Progress | — | — | REQ-004, REQ-006 |
| 3 | Phase 3: retention and legal-hold rewrite | In Progress | — | — | REQ-005 |
| 4 | Phase 4: documentation gates and anchor re-check | Pending | — | — | REQ-007 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-154236_01_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-180800_dedupdocs002_dedup-replay-safety-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-115438
- **Evidence revision**: {sha} — print with `uv run python tools/check_evidence_freshness.py record plans/20261202-115438_dedupdocs002_dedup-replay-safety-docs.md`
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 1; `scripts/mcp_servers/dedup_gate.py:262-290`, `scripts/mcp_servers/dispatch.py:256-322` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1 | AC-001 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; `scripts/shared/mcp_dedup_ledger.py` (`reconcile_execution`), `scripts/mcp_servers/dedup_gate.py` (`outcome_unknown` branch) | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1 | AC-002 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; `scripts/mcp_servers/dedup_gate.py:262-290` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1 | AC-003 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-004 | Required Changes bullet 4; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:218-232`, `:275`, `:281`, `:304-311` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 2 | AC-005 | Validation plan rows 1-2 | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet 5; `scripts/shared/mcp_dedup_ledger.py` (`purge_expired`) | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 3 | AC-004 | Validation plan row 5 | Confirmed by repository evidence |
| REQ-006 | Constraints; Step 2 inbound-anchor search (zero heading-anchor matches in `docs/`) | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 2 | AC-006 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-007 | Testing Expectations | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 4 | AC-007 | Validation plan rows 1-3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-154236 -->
