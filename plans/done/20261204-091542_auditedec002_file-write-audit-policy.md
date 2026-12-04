## Goal
- Record the owner decision on the File write dedicated-audit policy (mandatory fail-closed evidence) as an approved decision with date and decider, and close `UNK-02` and the dependent freeze blocker of the audit-emission-migration Plan (`auditsql003`). No code, test, or product-doc file changes in this Plan.

## Priority
Medium

## Scope
- **In-Scope**: Record the approved decision on the owning Plan entry (`rules/coding.md` Explicit sign-off gates, preferred channel): `UNK-02` becomes `False`, the Freeze status blocker caused by `UNK-02` is removed, the Phase 2 and release-unit "gated on UNK-02" notes and the Execution Status blocker entry are closed, the stale path of the archived policy issue is corrected, and the failed-append test requirement is added to the write-service rows.
- **Out-of-Scope**: Implementing the client append, the emission migration, or the fail-closed wiring (Plan `auditsql003` rows own them); the audit query interface (Plan `auditsql005`; `NC-004` stays open); the write-outcome vocabulary (the companion Plan `auditedec001`); the legacy JSON-lines removal (Plan `auditsql006`); any edit to a product doc, source file, or test file in this phase.
- **Dependencies**: Plan `auditsql002` (the event-store contract) is implemented, so the "frozen first" dependency of the Issue is met. The companion vocabulary decision Plan `auditedec001` is upstream of the assertion rows of Plan `auditsql003` and is already recorded; it is not a prerequisite of this Plan.

## Background
Plan `auditsql003` is `Draft` because of one open owner decision, `UNK-02`: whether the File write dedicated audit append is mandatory audit evidence or best-effort observability, which decides whether `scripts/mcp_servers/file/write_service.py` may report success when the append fails. The repository owner approved the decision on 2026-12-04 in the working session (decider: repository owner; reference: session statement of 2026-12-04 through the question dialog, recorded here as the maintainer statement required by `rules/coding.md` Explicit sign-off gates). Approved decision:
- The dedicated File write audit log is mandatory audit evidence under the fail-closed policy.
- `write_service` must not report success when the append fails: it reports the `applied_audit_failed` outcome, as `delete_service` already does.
- The decision applies inside ADR-018 INV-04 and INV-06 and does not narrow them.
- `NC-004` stays open for the audit query interface owned by Plan `auditsql005`.

Current source (checked in Step 2): `_write_audit_log()` in `scripts/mcp_servers/file/write_service.py` (line 134) swallows write errors; `scripts/mcp_servers/file/delete_service.py` writes the intent record with `fail_closed=True` (lines 163-165) and returns `APPLIED_AUDIT_FAILED` when the completion record fails (lines 176-184).

## Problem
`UNK-02` of Plan `auditsql003` stays `True`, so the Plan cannot be `Frozen` and no implementation procedure can be generated for its client and consumer rows. The write side and the delete side report success under different audit conditions, and an implementer would have to choose the policy.

## Reason for Change
`plan-to-implementation-procedure` stops on a blocking Unknown, and the Phase 2 release unit of Plan `auditsql003` is gated on this decision.

## Implementation Intent
Edit only the Plan `auditsql003` document: close `UNK-02` with the approval cited, remove the freeze blocker, and reflect the decision in the rows it shapes. Record, not implement. The consequence for the code is stated for the later rows: the write service's append becomes a client append under the fail-closed policy, a failed append yields `applied_audit_failed` (`no auto retry`, `NO_AUTO_RETRY_OUTCOMES`), and a new failed-append test is required.

## Requirements
- `REQ-001`: Record the policy decision on `UNK-02` of Plan `auditsql003` with date, decider, and reference: mandatory audit evidence under the fail-closed policy; `write_service` cannot report success on a failed append and reports `applied_audit_failed`; the decision sits inside ADR-018 INV-04 and INV-06.
- `REQ-002`: State the classification of the dedicated file: audit evidence written through the single client to `audit.sqlite`; it is not non-evidence observability, so no second destination exists (INV-06). Record the open `NC-004` as unchanged (query interface owned by Plan `auditsql005`).
- `REQ-003`: Update the dependent text of Plan `auditsql003` to match: the Freeze status note, the Assumptions bullet and the Risks bullet that name `UNK-02` as open (the Scope names no `UNK-02`), the "gated on UNK-02" notes of Phase 2 and Unit A, the Execution Status row note, the Blocker Log entry (resolved with date), and the stale path `issues/20261130-093457_filemcp005_audit-docs-write-policy.md` (archived), without reordering the Implementation Target Files table.
- `REQ-004`: Record in the `Related Tests` cell of the `write_service.py` row and the `MCP consumers` line of the Validation plan of Plan `auditsql003` that a new failed-append test (append failure returns `applied_audit_failed`, success is never reported) is required in `tests/mcp_servers/file/test_file_server_audit_records.py`, and that the existing delete tests stay green.
- `REQ-005`: Record the health and readiness impact: a dedicated-file failure is a failure of the single client path, so it is reported through the audit availability field owned by `UNK-05` of Plan `auditsql003`; the field name stays that Unknown's decision.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `plans/20261203-092459_auditsql003_audit-emission-migration.md` | Modify: close `UNK-02` with the approved decision, remove the `UNK-02` blocker from the Freeze status note, Assumptions, Risks, Phase 2, Unit A, Execution Status and Blocker Log, correct the archived policy-issue path, and add the failed-append test requirement to the `write_service.py` row's `Related Tests` cell and the Validation plan | The Plan is the owning entry for the decision record (`rules/coding.md` Explicit sign-off gates) and still names the decision as open | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; AC-1, AC-2, AC-3, AC-4, AC-5 | The Plan has `UNK-02` at line 371 as `True`, a Draft Freeze status at line 157, "gated on UNK-02" at lines 553, 618 and 673, an Assumptions bullet at lines 358-362 and a Risks bullet at lines 660-661 that name the decision as open, and an open Blocker Log entry at line 686 (re-measured 2026-12-04 after the READ-tool additions of the same day, checked in Step 3a of plan-to-implementation-procedure) | `tools/check_workitem_structure.py` (structure check of the edited Plan) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/file/write_service.py` | `_write_audit_log()` at line 134 swallows write errors; the behavior the decision changes later | REQ-001, REQ-004 |
| `scripts/mcp_servers/file/delete_service.py` | Intent record with `fail_closed=True` (lines 163-165) and `APPLIED_AUDIT_FAILED` on a failed completion record (lines 176-184); the model for the write side | REQ-001 |
| `scripts/shared/write_outcome.py` | `APPLIED_AUDIT_FAILED` is a member of `NO_AUTO_RETRY_OUTCOMES`, so a failed append is never retried automatically | REQ-001 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | INV-04 refuses a failed audit-required append, INV-06 forbids a second destination; the decision applies inside them | REQ-001, REQ-002 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `NC-004` (open, query interface) stays unchanged by this decision | REQ-002 |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Fail-open checklist; a mandatory classification removes the conflict with a best-effort write audit | REQ-001 |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Per-server decisions of 2026-11-27 apply to the legacy path and are superseded for a client consumer | REQ-003 |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | Existing dedicated-file tests; gains the failed-append test | REQ-004 |
| `tests/mcp_servers/file/test_delete_service.py` | Existing delete tests that must stay green | REQ-004 |
| `plans/done/20261204-091340_auditedec001_write-outcome-vocabulary-decision.md` | Precedent for recording an owner decision on the owning Plan | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): `UNK-02` of Plan `auditsql003` reads `False`, cites the 2026-12-04 approval, and states that `write_service` cannot report success on a failed append and reports `applied_audit_failed`.
- AC-2 (REQ-002): The decision text classifies the dedicated file as audit evidence consistent with INV-06, and `NC-004` is stated as still open for the query interface.
- AC-3 (REQ-003): No text of Plan `auditsql003` names `UNK-02` as open or gates a phase on it, the Blocker Log entry is resolved with the date, the Implementation Target Files row order is unchanged, and the archived policy-issue path is corrected.
- AC-4 (REQ-004): The `Related Tests` cell of the `write_service.py` row or the Validation plan names the new failed-append test and the delete tests that stay green.
- AC-5 (REQ-005): The health and readiness impact is recorded and points to `UNK-05` for the field name; `uv run python tools/check_workitem_structure.py --file plans/20261203-092459_auditsql003_audit-emission-migration.md` reports no new finding.

## Tests
- No code tests (documentation-only Plan). `REQ-001` to `REQ-005` are validated by `tools/check_workitem_structure.py` and a read-back of the edited rows (`rg -n "UNK-02" plans/20261203-092459_auditsql003_audit-emission-migration.md`).
- Downstream (owned by Plan `auditsql003`): a new test in `tests/mcp_servers/file/test_file_server_audit_records.py` proves that a failed append returns `applied_audit_failed` and never success; `tests/mcp_servers/file/test_delete_service.py` and `tests/mcp_servers/file/test_call_tool_validation.py` stay green.

## Documentation Impact
N/A: this Plan edits only a Plan document. The audit docs that describe the dedicated file (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`) and the `NC-004` evidence are edited by Plan `auditsql003` rows, not here.

## Assumptions
- The 2026-12-04 session statement of the repository owner is the maintainer statement that `rules/coding.md` Explicit sign-off gates requires; the decider is not named, as in ADR-018's Approval Record.
- The decision is a classification inside ADR-018 (INV-04, INV-06), so it needs no ADR amendment and no governance ledger entry; the active Needs-Confirmation inventory removes resolved items, so no item is added for it.
- Plan `auditsql003` already carries the rows (`write_service.py`, `delete_service.py`, the audit docs, the governance document) that implement the decision, so no target row is added or reordered.
- This Plan's single target is an in-repository Plan document; it is Path A (1 file, no interface, no schema change).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Closed 2026-12-04: a dedicated-file (client append) failure maps to health state `unavailable` for the audit capability of the File write server. The owner approved the recommendation (decider: repository owner; reference: session statement of 2026-12-04), consistent with ADR-018 Decision 7 and the Failure Policy: `degraded` never permits a skipped write | Nothing missing for the decision; the field and its name remain decided by `UNK-05` of Plan `auditsql003` in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Closed by the recorded approval; Plan `auditsql003` `UNK-05` applies `unavailable` when it names the field | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `plans/20261203-092459_auditsql003_audit-emission-migration.md` | Modify | Low (a Plan document with no code importers; it is read by `plan-to-implementation-procedure` and the plan checkers) | N/A | N/A | not applicable (rsynced) |

## Design
- Decision record location: the Plan entry, the preferred channel of `rules/coding.md` Explicit sign-off gates, as in the companion Plan `auditedec001`. The governance approval ledger records ADR decision approvals and the inventory removes resolved items, so no ledger entry is added; `NC-004` is not closed because its remaining question is the query interface owned by Plan `auditsql005`.
- Consequence for the code, recorded for the later rows only: the write service stops swallowing append errors; a failed append returns the `applied_audit_failed` outcome (a member of `NO_AUTO_RETRY_OUTCOMES`, so no unsafe automatic retry), like `delete_service`. This matches ADR-018 Decision 7: one fail-closed policy for every client.
- The stale reference: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md` is archived (`issues/done/`) and its own text recorded no approval; the decision record now lives on Plan `auditsql003`.
- Consumer scan: the decision changes no symbol, constant, or schema in this phase, so no consumer scan applies. Predictable fallout check: no code is added and no inventory or covered instruction file changes, so no module-size, pinned-count, or generated-block check is triggered.

## Implementation steps
1. **Phase 1: Record the decision on Plan `auditsql003`**
   - [ ] Close `UNK-02` in the Unknowns table with the approval cited, remove the `UNK-02` blocker from the Freeze status note, Assumptions, Risks, Phase 2 and Unit A text, the Execution Status note, and the Blocker Log, correct the archived policy-issue path, and add the failed-append test requirement and the health-impact pointer to `UNK-05` in `plans/20261203-092459_auditsql003_audit-emission-migration.md` (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `plans/20261203-092459_auditsql003_audit-emission-migration.md` | Structure and traceability check of the edited Plan | `uv run python tools/check_workitem_structure.py --file plans/20261203-092459_auditsql003_audit-emission-migration.md` | No new finding |
| `plans/20261203-092459_auditsql003_audit-emission-migration.md` | Read-back that no text names `UNK-02` as open and the row order is unchanged | `rg -n "UNK-02" plans/20261203-092459_auditsql003_audit-emission-migration.md` | Every hit reads closed |

## Risks
- **Risk**: The `applied_audit_failed` reuse for a failed write append is derived from the approved "cannot report success" plus the existing delete behavior, not separately named by the owner → **Mitigation**: It is the only existing outcome that is both a failure report and in `NO_AUTO_RETRY_OUTCOMES`; the companion Plan `auditedec001` approved no new outcome, so no other member exists.
- **Risk**: Making the append mandatory changes production behavior of a currently best-effort writer (an applied write may now be reported as `applied_audit_failed`) → **Mitigation**: The behavior change is owned by Plan `auditsql003` Phase 6 and its deploy hand-off; the failed-append test is required before that row is executed.
- **Risk**: Editing a Plan whose target table is `Draft` could be mistaken for reordering a frozen table → **Mitigation**: Row order is kept; only text is closed.
- **Risk**: The health effect of a failed append could be mapped inconsistently by the field decision → **Mitigation**: Closed by the owner approval of 2026-12-04 (`unavailable`, `UNK-01`); `UNK-05` of Plan `auditsql003` owns only the field name.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Record the decision on Plan `auditsql003` | Completed | — | 20261204-100046 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261204-093626_01_plans_20261203-092459_auditsql003_audit-emission-migration.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261204-073050_auditedec002_file-write-audit-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261204-091542
- **Evidence revision**: 85e9d8d9bf1006b2cf3e27b0f1d4fbcbbf00ccd8
- **Related target files**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (record the policy decision); Plan `auditsql003` `UNK-02` | `plans/20261203-092459_auditsql003_audit-emission-migration.md` | 1 | AC-1 | `tools/check_workitem_structure.py`; read-back of `UNK-02` | Explicit in issue |
| REQ-002 | Required Changes (state the classification); ADR-018 INV-04 and INV-06 | `plans/20261203-092459_auditsql003_audit-emission-migration.md` | 1 | AC-2 | `tools/check_workitem_structure.py`; read-back of the decision text | Confirmed by repository evidence |
| REQ-003 | Required Changes (update the `UNK-02` row); Plan `auditsql003` Freeze status note | `plans/20261203-092459_auditsql003_audit-emission-migration.md` | 1 | AC-3 | `rg -n "UNK-02"` on Plan `auditsql003`; structure check | Explicit in issue |
| REQ-004 | Testing Expectations (a mandatory classification requires a failed-append test) | `plans/20261203-092459_auditsql003_audit-emission-migration.md` | 1 | AC-4 | `tools/check_workitem_structure.py`; read-back of the `write_service.py` row | Explicit in issue |
| REQ-005 | Required Changes (health and readiness impact); `UNK-05` of Plan `auditsql003` | `plans/20261203-092459_auditsql003_audit-emission-migration.md` | 1 | AC-5 | `tools/check_workitem_structure.py`; read-back of the health line | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261204-093626 -->
