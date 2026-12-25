## Goal
- Write the authorize, wait and map sequence of the two shutdown WAL steps once.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Step order, deadlines, `_WORKER_REPORT_GRACE_S`, `WalCheckpointManager`.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
- `_step_checkpoint` and `_step_backup` repeat the gate authorization, bounded wait, exception mapping and error-list mapping.

## Reason for Change
See the source Issue.

## Implementation Intent
`_run_wal_step` takes the gate step, display word, label prefix, window and the bound worker method; it calls the worker inside `authorize`, as today. The value is `None` only when the worker did not return.

## Requirements
- `REQ-001`: One helper runs a WAL worker and returns its value with the `_StepResult`; log messages, labels, details, outcomes, skip conditions and `CancelledError` propagation are unchanged, and `checkpoint_truncated` is set only when the worker returned.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/resource_shutdown_coordinator.py` | Modify `_step_checkpoint` and `_step_backup`; add `_run_wal_step`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/resource_shutdown_coordinator.py` `_step_checkpoint`, `_step_backup` (checked in Step 2) | `tests/agent/test_resource_shutdown_coordinator.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): One helper runs a WAL worker and returns its value with the `_StepResult`; log messages, labels, details, outcomes, skip conditions and `CancelledError` propagation are unchanged, and `checkpoint_truncated` is set only when the worker returned. `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_repl.py` and `tests/agent/test_repl_shutdown_machine.py` pass unchanged.

## Tests
- `REQ-001`: `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_repl.py` and `tests/agent/test_repl_shutdown_machine.py` pass unchanged.

## Documentation Impact
N/A: internal cleanup.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/resource_shutdown_coordinator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- `_run_wal_step` takes the gate step, display word, label prefix, window and the bound worker method; it calls the worker inside `authorize`, as today. The value is `None` only when the worker did not return.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/resource_shutdown_coordinator.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: The worker coroutine is created outside the gate authorization. → **Mitigation**: Pass the method, not a coroutine.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-222041 |  |
| 2 | Phase 2 | Completed | 20261225-222048 | 20261225-222048 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-221354_01_scripts_agent_resource_shutdown_coordinator.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210328_shutwal001_merge-shutdown-wal-steps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-221303
- **Evidence revision**: 4c886ee7a2d5aae395f0e1d5813a2f67e7faf283
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/resource_shutdown_coordinator.py` | 1 | AC-1 | `tests/agent/test_resource_shutdown_coordinator.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-221354 -->
