## Goal
- A maintenance command that may still run is reported as an unknown outcome, never as refused or unreachable.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Background job tracking, progress, the append timeout.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_maintenance_dispatch` answers every timeout with `store_refused`, and the CLI waits a constant 5 seconds and reports a slow reply as unreachable.

## Reason for Change
See the source Issue.

## Implementation Intent
Reuse `_timeout_code` for maintenance jobs; derive the CLI wait from the Writer configuration.

## Requirements
- `REQ-001`: A running job past the wait is answered `append_unknown`; a job cancelled before start stays `store_refused`.
- `REQ-002`: The CLI waits longer than the configured server timeout and reports a lost or unknown reply as outcome unknown, distinct from a connect failure.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Modify the `_maintenance_dispatch` timeout reply. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/audit_store/writer_server.py` (checked in Step 2) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/maintenance_cli.py` | Modify `run_command` and `main`. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/audit_store/maintenance_cli.py` (checked in Step 2) | `tests/audit_store/test_maintenance_cli.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Modify the tests. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/audit_store/test_writer_server.py` (checked in Step 2) | itself | Verified |
| `tests/audit_store/test_maintenance_cli.py` | Modify the tests. | REQ-002 requires it. | REQ-002 / AC-2 | `tests/audit_store/test_maintenance_cli.py` (checked in Step 2) | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | Modify the maintenance socket text. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `docs/41_db/db_10_audit_store.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/ipc_protocol.py` | Closed reply code set. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A running job past the wait is answered `append_unknown`; a job cancelled before start stays `store_refused`.
- `AC-2` (`REQ-002`): The CLI waits longer than the configured server timeout and reports a lost or unknown reply as outcome unknown, distinct from a connect failure.

## Tests
- `REQ-001`: `uv run pytest tests/audit_store -q`.
- `REQ-002`: `uv run pytest tests/audit_store -q`.

## Documentation Impact
Update the maintenance socket failure behavior.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_cli.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low | N/A | N/A | not applicable |
| `tests/audit_store/test_maintenance_cli.py` | Modify | Low | N/A | N/A | not applicable |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- CLI wait = `request_timeout_seconds` + 5 s; exit code 2 for unknown outcomes.
- Owner decision (recommended option): no separate larger server wait for long commands.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/audit_store/writer_server.py` (REQ-001).
2. **Phase 2**
   - [ ] Change `scripts/audit_store/maintenance_cli.py` (REQ-002).
3. **Phase 3**
   - [ ] Change `tests/audit_store/test_writer_server.py` (REQ-001).
4. **Phase 4**
   - [ ] Change `tests/audit_store/test_maintenance_cli.py` (REQ-002).
5. **Phase 5**
   - [ ] Change `docs/41_db/db_10_audit_store.md` (REQ-001, REQ-002).
6. **Phase 6**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/audit_store -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A script reading exit code 1 for this case sees 2. → **Mitigation**: The code was never sent by maintenance before; the document states exit 2.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-001724 | 20261226-001724 |  |
| 2 | Phase 2 | Completed | 20261226-001724 | 20261226-001724 |  |
| 3 | Phase 3 | Completed | 20261226-001724 | 20261226-001724 |  |
| 4 | Phase 4 | Completed | 20261226-001724 | 20261226-001724 |  |
| 5 | Phase 5 | Completed | 20261226-001724 | 20261226-001724 |  |
| 6 | Phase 6 | Completed | 20261226-001724 | 20261226-001724 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001658_01_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001658_02_scripts_audit_store_maintenance_cli.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001658_05_docs_41_db_db_10_audit_store.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-000044_auditmaint001_wait-for-maintenance-results.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-001651
- **Evidence revision**: f95801ab11899199502e7581097672cba0dac900
- **Related target files**: `scripts/audit_store/writer_server.py`, `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_maintenance_cli.py`, `docs/41_db/db_10_audit_store.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/writer_server.py` | 1 | AC-1 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/maintenance_cli.py` | 2 | AC-2 | `tests/audit_store/test_maintenance_cli.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_writer_server.py` | 3 | AC-1 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/audit_store/test_maintenance_cli.py` | 4 | AC-2 | `tests/audit_store/test_maintenance_cli.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/41_db/db_10_audit_store.md` | 5 | AC-1, AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_10_audit_store.md` | 5 | AC-1, AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001658 -->
