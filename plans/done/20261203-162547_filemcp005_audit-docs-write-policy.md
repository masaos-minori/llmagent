## Goal
- Record the owner decision on the File write dedicated-audit (Layer 3) failure policy as an explicit documented policy, define the three-layer audit model's destinations, producers, and fields unambiguously, correct the one field description that differs from the implementation, and add the test that proves the approved best-effort behavior.

## Priority
Medium

## Scope
- **In-Scope**: the audit guide (`mcp_02_03`), the audit-log reading guide (`mcp_06_05`), and the File write and delete server document (`mcp_04_02`); one added test proving the approved best-effort policy; definition of the health and readiness impact of Layer 2 and Layer 3 audit failures.
- **Out-of-Scope**: regenerating or modifying the combined `22_mcp_all` document; changing the File delete intent and completion audit policy; Agent Layer 1 audit behavior; the `mcp_02_03` Write outcomes section, which is owned by the frozen filemcp001 plan's schema rows and the frozen filemcp003 plan's `write_outcome` field row — this Plan links to it and does not restate it.
- **Dependencies**: the owner decision was obtained on 2026-12-03 during this cycle: File write Layer 3 is best-effort supplemental observability (current behavior confirmed as the policy, not an implementation accident). Section serialization: `mcp_02_03` and `mcp_04_02` are also targeted by the frozen filemcp001 and filemcp003 plans; this Plan writes the three-layer destination definitions, the audit-write failure policy record, and the health-impact statement, and MUST run after the filemcp003 plan's `mcp_02_03` row so the `applied_audit_failed` and `write_outcome` wording follows filemcp003 rather than being restated.
  - **Depends on**: the frozen filemcp003 plan (`plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`) for the structured write-outcome wording in `mcp_02_03` and `mcp_04_02`; no blocking dependency otherwise.

## Background
Filed from the local note `memo-issue.md` (Issue 5). Re-verified against current source on 2026-12-03:
- Confirmed (`Explicit in code`): `scripts/mcp_servers/file/write_service.py:134-149` — the dedicated record is appended after the write and the postcondition check; writing errors are logged but never propagated. `scripts/mcp_servers/file/delete_service.py:90-108` — intent-phase failure raises before the destructive call (fail closed); completion-phase failure is reported as `applied_audit_failed` because the delete already landed.
- Confirmed (`Explicit in docs`): `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:30,52,62` already describes both behaviors, the dedicated-field shapes, the absence of `X-Session-Id`/`X-Request-Id` correlation fields, and the per-server audit-write failure policies; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:33,46` describes the same behaviors per server.
- Not reproduced: the note's claim that the audit guide contradicts itself about Layer 2 destinations. `mcp_02_03:24-28` names producers, `mcp_06_05:15,53-56` names destinations, and `scripts/mcp_servers/audit.py::_audit_log` (last statement, `server_logger.info(...)`) writes the shared record to the server's own application log. No contradiction exists; what is missing is the destination in the `mcp_02_03` model itself, which Required Changes item 1 defines.
- Confirmed as one field-description error: `docs/22_mcp/mcp_06_05_reading-audit-logs.md:45` lists `path` as a component of the File write dedicated record, but the write record format (`scripts/mcp_servers/file/write_service.py:137`) has no standalone `path=` field; the path appears inside the `before=`/`after=` state values (`path=<p>,size=<n>`). The delete description matches `scripts/mcp_servers/file/delete_service.py:100-101`.
- Not reproduced: the generic-versus-classified outcome separation claim. `mcp_02_03:42` defines the shared-record `outcome` values and `mcp_02_03:108-116` separates the classified write outcomes; the separation already exists. The frozen filemcp003 plan adds an optional `write_outcome` field to `CallToolResponse`/`ToolCallResult`, which will change the `mcp_02_03:110` "not a field of `ToolCallResult`" statement when implemented; this Plan does not restate that section and its wording follows filemcp003.
- Not reproduced: the pre-production checklist conflict. `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md:28` is a pre-production precondition (the audit log path is configured and writable), which is compatible with a best-effort runtime policy; nothing needs removing.
- Resolved (issue `不明`, runbook location): no audit retention or rotation runbook exists in `docs/`; the only rotation references are the DB backup/rotation helpers in `docs/90_deployment/deployment_01_deployment.md:294`, which do not cover audit logs. The File write production deployment settings are not configuration keys: the audit destination is a hardcoded constant, `AUDIT_LOG_PATH` (`scripts/mcp_servers/file/write_service.py:45`; `scripts/mcp_servers/file/delete_service.py:60`, with the comment that `audit_log_path` was removed from the config layer).
- Confirmed test gap: `tests/mcp_servers/file/test_file_write_mcp_service.py` proves audit record content (`test_successful_write_emits_audit_record_with_before_after_and_user`, `test_edit_emits_audit_record`) but no test proves the best-effort failure behavior. The approved policy requires that test.
- Health impact: only cicd-mcp reports audit-write failures in `/health` (`audit_failure_count`, `scripts/mcp_servers/cicd/cicd_server.py:274`, described at `mcp_02_03:62`); File server audit failures have no health-registry impact. The required definition of Layer 2/Layer 3 health impact is the missing statement, not a contradiction.

## Problem
The three-layer audit model in `mcp_02_03` names producers but not destinations, the File write Layer 3 failure policy is an undocumented design choice (implementation is best-effort while the delete side is fail-closed), one field description in the reading guide differs from the implementation, and no test proves the write-side best-effort behavior.

## Reason for Change
The policy choice has an operational consequence (an applied write may have no dedicated record) and is now an explicit owner decision, recorded 2026-12-03: best-effort supplemental observability. Documentation must state it as policy, and a test must lock it. Priority Medium: documentation/policy clarity without an observed incident.

## Implementation Intent
Record the approved policy (best-effort supplemental, current behavior confirmed as policy) in the audit guide and the File server document; define destinations, producers, and fields for the three layers; define the health and readiness impact of Layer 2 and Layer 3 failures; correct the File write field description; add a test proving an audit-write failure cannot turn an applied write into a retryable error. Never convert an applied write into an automatically retryable failure. Link to the filemcp003 plan's structured-outcome wording rather than restating it.

## Requirements
- `REQ-001`: Define the three-layer audit model's destinations, producers, and fields in `mcp_02_03` (Layer 1 Agent `audit.log`, Layer 2 per-server application log, Layer 3 dedicated files), naming where each layer is written.
- `REQ-002`: Correct the File write dedicated-record description in `mcp_06_05`: no standalone `path=` field; the path appears inside the `before=`/`after=` state values.
- `REQ-003`: Record the approved owner decision — File write Layer 3 is best-effort supplemental observability — as the explicit policy in `mcp_02_03` and reference it in `mcp_04_02`.
- `REQ-004`: Define the health and readiness impact of Layer 2 and Layer 3 audit failures in `mcp_02_03`: no health impact for the File servers; cicd-mcp is the only server reporting `audit_failure_count`; no audit-failure path causes unsafe automatic retry.
- `REQ-005`: Add the test that proves the approved policy: a failing dedicated write-audit write does not propagate and does not turn an applied write into a retryable error.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b, 2026-12-03: all 4 rows `Verified`; `finalize_plan.py` pre-freeze checks passed; every row exists, requires modification, carries evidence from Step 2/3, and links to a Plan requirement).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: add per-layer destination definitions to the three-layer model; record the approved best-effort policy for File write Layer 3; add the Layer 2/Layer 3 health-impact statement; do not restate the Write outcomes section owned by the filemcp003 plan | The model names producers only; the policy is undocumented; the health impact is undefined | REQ-001, REQ-003, REQ-004; AC-1, AC-3, AC-4 | Lines 24-28 (producers), 42 (generic outcomes), 62 (per-server policies); destinations currently only in `mcp_06_05:15,53-56`; code confirms `audit.py::_audit_log` writes to the application log | `tests/mcp_servers/file/test_file_server_audit_records.py` | Verified |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify: correct the File write dedicated-record description to match the record format | Line 45 lists `path` as a standalone component; the write format has no `path=` field | REQ-002; AC-2 | Line 45 against `scripts/mcp_servers/file/write_service.py:137`; delete description at line 43 matches `delete_service.py:100-101` | `tests/mcp_servers/file/test_file_write_mcp_service.py` (`test_successful_write_emits_audit_record_with_before_after_and_user`) | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify: label the File write audit behavior as the approved best-effort policy by reference to `mcp_02_03`; no restatement of outcome wording (section serialization with the filemcp003 plan) | The factual behavior is described but not identified as an approved policy decision | REQ-003; AC-3 | Line 33 ("never propagates an error") already matches the code; policy ownership recorded in `mcp_02_03` | `tests/mcp_servers/file/test_file_server_audit_records.py` | Verified |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify: add the audit-failure test the approved policy requires — a failing dedicated audit write is logged, not propagated, and the applied write stays applied | No test currently proves the best-effort failure behavior | REQ-005; AC-4, AC-5 | Audit tests at lines 813-855 cover record content only; no failure-behavior test exists | new test in this file | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/audit.py` | `_audit_log` proves the Layer 2 destination is the server application log (`server_logger.info(...)`) | REQ-001 |
| `scripts/mcp_servers/file/write_service.py` | The record format without a standalone `path=` field, the best-effort policy text, and the hardcoded `AUDIT_LOG_PATH` production destination | REQ-002, REQ-003 |
| `scripts/mcp_servers/file/delete_service.py` | The fail-closed intent policy that the documents contrast with the write-side best-effort policy | REQ-003 |
| `scripts/mcp_servers/cicd/cicd_server.py` | `audit_failure_count` is the only health-reported audit failure counter | REQ-004 |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Delegates audit field definitions to `mcp_02_03`; confirms no change is needed there (claim not reproduced) | REQ-001 |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | The writable-audit-path precondition is compatible with the best-effort policy; confirms no conflicting requirement to remove | REQ-003, AC-4 |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | Confirms the shared-record outcome vocabulary the three-layer model must keep separate from classified write outcomes | REQ-001 |
| `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md` | The frozen plan whose `mcp_02_03` and `mcp_04_02` rows own the structured write-outcome wording this Plan must follow, not restate | REQ-003, section serialization |

## Acceptance Criteria
- AC-1: log destinations, producers, and fields are defined consistently across the audit guide and the reading guide (three layers, each named once).
- AC-2: the File write and delete dedicated-record field descriptions match the implementation and tests.
- AC-3: the File write dedicated-audit policy is explicit and approved (best-effort supplemental, decision recorded 2026-12-03).
- AC-4: implementation, production checklist, health behavior, and documentation agree; no conflicting requirement is removed because none exists.
- AC-5: no audit-failure path causes unsafe automatic retry, proven by the added test.
- AC-6: documentation checks pass (`uv run python tools/check_docs_consistency.py --domain mcp`).

## Tests
- Add to `tests/mcp_servers/file/test_file_write_mcp_service.py`: a test that makes the dedicated audit write fail (unwritable path or injected `OSError`) and asserts the applied write returns normally, no exception propagates, and the result is not classified as retryable.
- Run existing cited tests: `tests/mcp_servers/file/test_file_write_mcp_service.py` (audit section), `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/file/test_delete_service.py` (`test_write_audit_log_creates_file_and_appends`).
- Documentation checks: `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/check_docs_quality.py` on the changed docs (AC-6).

## Documentation Impact
Documentation must be updated: the audit guide (`mcp_02_03`), the audit-log reading guide (`mcp_06_05`), and the File write and delete server document (`mcp_04_02`). Record intent, the owner decision, failure behavior, and operational notes per `skills/DESIGN.md` Docs content policy. Claims that could not be reproduced (Layer 2 contradiction, outcome-separation gap, checklist conflict) are recorded in Background, not fixed. `security_02` and `mcp_06_13` need no change.

## Assumptions
- The owner decision is final for this cycle: best-effort supplemental observability (current behavior confirmed as policy); no behavior change follows.
- Section serialization is sufficient for the documents shared with the filemcp001 and filemcp003 plans: this Plan writes the three-layer destination/policy/health statements; the outcome-wording sections remain owned by those plans.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an audit retention or rotation runbook exists outside `docs/` (operational infrastructure, not in the repository) | No repository or deployment file references an audit-log rotation policy | None in scope; the documents must not reference a nonexistent runbook. Resolved this cycle: none exists in `docs/`; audit destinations are hardcoded constants | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low (docs-only; section serialization with the frozen filemcp001 and filemcp003 plans) | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify | Low (docs-only) | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low (docs-only; section serialization with the frozen filemcp001 and filemcp003 plans) | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify | Low (test-only; single-file characterization coverage of an existing behavior) | 1 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (documentation plus one test; no production behavior change — the approved policy confirms current behavior). Design decisions:

- Decision as policy record: the best-effort choice is recorded as an approved owner decision in `mcp_02_03`, the single normative source for audit policies, and `mcp_04_02` references it rather than restating it.
- Authority separation: the three-layer destination definitions extend the existing model table without duplicating the field list owned by `mcp_02_03`; the `mcp_06_05` write-record correction aligns with the record format in `write_service.py:137`, not with the summary comment.
- Claim discipline: the three memo claims that could not be reproduced (Layer 2 contradiction, outcome-separation gap, checklist conflict) are recorded as not reproduced; no fix is invented for them.
- Serialization: `mcp_02_03` and `mcp_04_02` are shared with the frozen filemcp001 and filemcp003 plans; this Plan's rows write the destination/policy/health statements, and outcome wording follows filemcp003 (its `write_outcome` field will supersede the current "not a field of `ToolCallResult`" statement when implemented).
- Retry safety: the added test locks the invariant that an audit failure never turns an applied write into a retryable failure, consistent with `mcp_02_03` Write outcomes (never automatic retry).

## Implementation steps

1. **Phase 1: Three-layer model and policy record**
   - [ ] Define per-layer destinations, producers, and fields in the audit guide model table (REQ-001; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
   - [ ] Record the approved best-effort policy for File write Layer 3 and the Layer 2/Layer 3 health-impact statement (REQ-003, REQ-004; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
2. **Phase 2: Field description correction**
   - [ ] Correct the File write dedicated-record description: path appears inside the before/after state, no standalone field (REQ-002; `docs/22_mcp/mcp_06_05_reading-audit-logs.md`)
3. **Phase 3: Server document policy reference**
   - [ ] Label the write audit behavior as the approved policy by reference to the audit guide, without restating outcome wording (REQ-003; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`)
4. **Phase 4: Policy test**
   - [ ] Add the audit-failure test proving best-effort non-propagation and no unsafe retry (REQ-005; `tests/mcp_servers/file/test_file_write_mcp_service.py`)
5. **Phase 5: Verification**
   - [ ] Run the cited audit tests, the added test, and `uv run python tools/check_docs_consistency.py --domain mcp` plus `uv run python tools/check_docs_quality.py` (AC-5, AC-6; all rows)

### Release units
N/A: no release unit — documentation and test phases validate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Consistency against the audit code and cited tests | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run pytest tests/mcp_servers/file/test_file_server_audit_records.py` | Destinations and policy statements match code; no findings |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Field description against the record format and test | `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Write-record description matches `write_service.py:137` |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Policy reference resolves to the audit guide; no restated outcome wording | `uv run python tools/check_docs_consistency.py --domain mcp` | Policy recorded by reference; serialization respected |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Unit test of the approved best-effort policy | `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py` | New test passes; audit failure does not propagate; applied write stays applied |

## Risks
- **Risk**: the shared documents `mcp_02_03` and `mcp_04_02` may conflict with the frozen filemcp001 and filemcp003 plans' rows → **Mitigation**: section serialization stated in Scope; this Plan writes destination/policy/health statements only and follows filemcp003's outcome wording; the post-freeze overlap check re-checks the rows.
- **Risk**: the added test could encode a retry classification that belongs to the transport layer rather than the service → **Mitigation**: assert only the service-level invariant from the policy (failure logged, not propagated, result stays applied); do not assert transport retry behavior.
- **Risk**: `mcp_02_03:110` will read as stale once the filemcp003 plan is implemented → **Mitigation**: this Plan does not modify that line; the filemcp003 plan's docs row updates it at implementation time.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Three-layer model and policy record | Completed | — | 20261203-232245 | procedure documents generated this cycle |
| 2 | Phase 2: Field description correction | Completed | — | 20261203-232341 | procedure documents generated this cycle |
| 3 | Phase 3: Server document policy reference | Completed | — | 20261203-232450 | procedure documents generated this cycle |
| 4 | Phase 4: Policy test | Completed | — | 20261203-234434 | procedure documents generated this cycle |
| 5 | Phase 5: Verification | Completed | 20261203-234452 | 20261203-234452 | full validation sequence via run_validation_gates --full: pytest full suite Pass, diff-cover Pass, docs checkers Pass; bandit and pre-commit suppression hook Fail on pre-existing findings outside this cycle's diff (unrelated to the procedure rows) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 0 | Owner decision on the File write Layer 3 failure policy (issue `不明`) | Yes — best-effort supplemental observability, confirmed by the owner during the 2026-12-03 cycle | 2026-12-03 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261203-223117_01_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261203-223117_02_docs_22_mcp_mcp_06_05_reading-audit-logs.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-223117_03_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-223117_04_tests_mcp_servers_file_test_file_write_mcp_service.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-162547
- **Evidence revision**: 491371c1bfc6dda6529f57bbd59aa2b6978eb970 — recorded with `tools/check_evidence_freshness.py record` at 2026-12-03; the plan's `{sha}` placeholder was resolved by adversarial verification in this cycle (claims re-verified in full at that revision)
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `tests/mcp_servers/file/test_file_write_mcp_service.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes item 1 + Background (model names producers only; destinations in `mcp_06_05:15,53-56`; `audit.py::_audit_log` writes to the application log) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 1 | AC-1 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes item 2 + Background (claim partially confirmed: `mcp_06_05:45` lists a standalone `path`; format at `write_service.py:137` has none) | `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | 2 | AC-2 | `tests/mcp_servers/file/test_file_write_mcp_service.py` (`test_successful_write_emits_audit_record_with_before_after_and_user`) | Confirmed by repository evidence |
| REQ-003 | Required Changes items 3-4 + owner decision recorded 2026-12-03 (best-effort supplemental); `mcp_02_03:62`, `mcp_04_02:33` | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 1 | AC-3 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-003 | Owner decision + `mcp_04_02:33` (factual behavior described, not labeled as policy) | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 3 | AC-3 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-004 | Required Changes item 6 + Background (`audit_failure_count` only in `cicd_server.py:274`; no File health impact); checklist conflict claim not reproduced | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 1 | AC-4 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations + Background test gap (audit tests at `test_file_write_mcp_service.py:813-855` cover record content only) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 4 | AC-5 | new test in this file | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-223117 -->
