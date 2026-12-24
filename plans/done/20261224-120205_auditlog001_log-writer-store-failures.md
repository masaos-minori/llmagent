## Goal
- Every failed store operation of the audit Writer leaves a server-side log record.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `scripts/audit_store/writer_server.py` catches `Exception` in the append and maintenance handlers and returns `ERR_STORE_REFUSED`.
- The module logs only at debug level.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed that both handlers return `store_refused` without a log.
- Refuted part of the framing: the handlers are not the right place. A job that fails after the request timed out never reaches them (the reply is `append_unknown`), so the log belongs in the worker loop.

## Problem
Hash-chain damage, a full disk, and a programming error look the same to the operator, in the store that holds audit evidence.

## Reason for Change
A failure in the evidence store leaves no server-side record.

## Implementation Intent
Log at the single place where the worker thread captures the exception, plus the maintenance wait timeout.

## Requirements
- `REQ-001`: A failed append or maintenance job produces one error record naming the exception type, including after the request timed out.
- `REQ-002`: Replies are unchanged and no event content is logged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Modify: log in the worker `except` and on maintenance timeout. | The refusal is silent. | REQ-001, REQ-002; AC-1, AC-2 | `item.future.set_exception(exc)` (checked in Step 2) | `tests/audit_store/test_writer_server.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Modify: add the logging cases. | No test covers it. | REQ-001, REQ-002; AC-1, AC-2 | existing server tests (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Forced-failure tests assert one record for append, maintenance, and late failure.
- `AC-2` (`REQ-002`): The same tests assert the reply code and that payload values are absent from the log.

## Tests
- caplog assertions on forced failures.

## Documentation Impact
None: no document lists the Writer's log output.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_writer_server.py` | Modify | Low | N/A | N/A | rsynced |

## Design
In the worker loop's `except`, log at error level the job kind and exception type; add the message only for `AuditStoreError`, whose text names no event content. `AuditPersistedDuplicateError` is a successful resend and is not logged as an error. Logging in the worker also records a failure that happens after the requester timed out. `_maintenance_dispatch` logs a warning on timeout. Replies are unchanged.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/audit_store/test_writer_server.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An exception message carries event data → **Mitigation**: Only `AuditStoreError` text is logged; other errors log the type.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130116 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121347_01_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115023_auditlog001_log-writer-store-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120205
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/writer_server.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/writer_server.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121347 -->
