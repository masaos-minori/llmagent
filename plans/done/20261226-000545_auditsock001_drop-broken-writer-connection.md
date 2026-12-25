## Goal
- A Writer connection with a failed or interrupted exchange is never reused.

## Priority
High

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Frame protocol, reply codes, Writer server, pipelining.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_sent_receive()` swallows send and receive failures, so `_exchange()` neither drops the socket nor retries; a late reply is returned as the next append's success.

## Reason for Change
See the source Issue.

## Implementation Intent
Do the send and receive inside `_exchange()` with a sent flag, and drop on every failure.

## Requirements
- `REQ-001`: Any send or receive failure or interrupt drops the connection, so a later request reads only its own reply.
- `REQ-002`: A request not sent on a reused connection is retried once on a new one; a sent request is never resent and still raises AuditAppendUnknownError.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/socket_writer.py` | Modify `_exchange` and `_open` to drop a broken connection. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/audit_store/socket_writer.py` (checked in Step 2) | `tests/audit_store/test_socket_writer.py` | Verified |
| `tests/audit_store/test_socket_writer.py` | Modify the stub and add regression tests. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/audit_store/test_socket_writer.py` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/ipc_protocol.py` | Frame errors raised by send and receive. | REQ-001 |
| `docs/41_db/db_10_audit_store.md` | Append outcome text. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Any send or receive failure or interrupt drops the connection, so a later request reads only its own reply.
- `AC-2` (`REQ-002`): A request not sent on a reused connection is retried once on a new one; a sent request is never resent and still raises AuditAppendUnknownError.

## Tests
- `REQ-001`: `uv run pytest tests/audit_store -q`.
- `REQ-002`: `uv run pytest tests/audit_store -q`.

## Documentation Impact
N/A: db_10 already states the sent-without-acknowledgement outcome.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/socket_writer.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_socket_writer.py` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: A.
- `_exchange()` owns the sent flag; `_sent_receive` and `_send_receive` are removed.
- `BaseException` also drops the socket: an interrupt between send and receive leaves a stale reply.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/audit_store/socket_writer.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `tests/audit_store/test_socket_writer.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/audit_store -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A retry could duplicate a record. → **Mitigation**: Retry only when the send itself failed, so no complete frame reached the Writer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-000642 | 20261226-000642 |  |
| 2 | Phase 2 | Completed | 20261226-000642 | 20261226-000642 |  |
| 3 | Phase 3 | Completed | 20261226-000642 | 20261226-000642 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-000551_01_scripts_audit_store_socket_writer.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-000011_auditsock001_drop-broken-writer-connection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-000545
- **Evidence revision**: d2edec1230e7ebea41d40f6bab031bcfa8248913
- **Related target files**: `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/socket_writer.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_socket_writer.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/socket_writer.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_socket_writer.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_socket_writer.py` | 2 | AC-1, AC-2 | `tests/audit_store/test_socket_writer.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/audit_store/test_socket_writer.py` | 2 | AC-1, AC-2 | `tests/audit_store/test_socket_writer.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-000551 -->
