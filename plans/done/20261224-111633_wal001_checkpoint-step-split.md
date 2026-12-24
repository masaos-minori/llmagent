## Goal
- `_checkpoint_step` is radon B or better, with the PASSIVE and TRUNCATE phases in their own methods.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `scripts/agent/wal_checkpoint_manager.py:195-282`: `_checkpoint_step` runs inside
  `asyncio.to_thread` (L193); its docstring pins the contract "the connection never leaves
  this worker thread" (L198).
- radon cc (measured 2026-12-24): `M 195:4 WalCheckpointManager._checkpoint_step - C (18)`.
  The module's other hotspot, `_backup_step` (C(11)), is out of scope.
- Structure (code reading, 2026-12-24): journal-mode guard, then the PASSIVE attempt
  (interrupt check, no-progress detection), then the TRUNCATE retry loop
  (`_MAX_TRUNCATE_ATTEMPTS`, `_stop_reason`, `_backoff_sleep`) — eight scattered
  `return False, errors` sites — all inside one `with SQLiteHelper(...)` block and a
  `finally` that clears the interrupt handler.
- Outcomes are a `(success: bool, errors: list[tuple[str, str]])` pair with three distinct
  error kinds (`_interrupted_error`, `wal_checkpoint_no_progress`,
  `wal_checkpoint_truncate`) — the result contract consumed by `checkpoint_sync` callers.

Adversarial verification (2026-12-24):
- Confirmed C(18).
- The suite asserts no `wal_checkpoint_truncate` result, so retry exhaustion is uncovered.
- A consolidated stop/deadline check would merge three different error messages; it is left out.

## Problem
Tracing the worst path (PASSIVE fails, TRUNCATE retries, backoff interrupted by stop or
deadline) requires holding three interleaved try blocks and eight exit sites in mind. A new
checkpoint mode or retry-policy change means editing inside the interleaving, risking the
interrupt-handler cleanup or a stop-seen check. This is the shutdown path, where a
regression stays invisible until an incident.

## Reason for Change
Pure maintainability on a shutdown-critical path: each phase becomes a named method with one
exit vocabulary, and the controller keeps only connection ownership and control flow. No
behavior change is intended; the existing suite is the characterization baseline.

## Implementation Intent
Split the two phases into methods that receive the open connection.

## Requirements
- `REQ-001`: The controller is radon B or better and each new method C or better.
- `REQ-002`: Results, error entries, log lines, and the one-thread connection rule are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/wal_checkpoint_manager.py` | Modify: extract the two phase methods. | Three interleaved try blocks. | REQ-001, REQ-002; AC-1, AC-2 | `radon cc` C(18) (checked in Step 2) | `tests/agent/test_wal_checkpoint_manager.py` | Verified |
| `tests/agent/test_wal_checkpoint_manager.py` | Modify: add the uncovered paths before the split. | No test asserts `wal_checkpoint_truncate`. | REQ-002; AC-2 | existing suite (checked in Step 2) | `tests/agent/test_wal_checkpoint_manager.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | The connection and interrupt API | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `radon cc` reports the grades.
- `AC-2` (`REQ-002`): The existing suite passes unedited, and new tests cover retry exhaustion and a PASSIVE interrupt.

## Tests
- Add the missing cases first, run them on the unchanged code, then split.

## Documentation Impact
None: no behavior change.

## Assumptions
- The docstring rule that the connection never leaves the worker thread stays and is restated on both methods.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/wal_checkpoint_manager.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_wal_checkpoint_manager.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`_run_passive(db, stop)` returns the final result, or `None` to fall back to TRUNCATE; `_run_truncate_with_retries(db, deadline, stop)` returns the final result. The controller keeps the connection, the interrupt handler and its `finally`, and the journal-mode guard. No new consolidated stop/deadline helper: the three checks record different errors and the existing module functions already own them.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/agent/wal_checkpoint_manager.py`, `tests/agent/test_wal_checkpoint_manager.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/test_wal_checkpoint_manager.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A shutdown path regresses unseen → **Mitigation**: Characterization tests for exhaustion and interrupt are added first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-112851 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-112126_01_scripts_agent_wal_checkpoint_manager.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-105215_wal001_checkpoint-step-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-111633
- **Evidence revision**: b261eb7d09f2bffb008659958a37a03209c307eb
- **Related target files**: `scripts/agent/wal_checkpoint_manager.py`, `tests/agent/test_wal_checkpoint_manager.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/wal_checkpoint_manager.py` | 1 | AC-1, AC-2 | `tests/agent/test_wal_checkpoint_manager.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/wal_checkpoint_manager.py` | 1 | AC-1, AC-2 | `tests/agent/test_wal_checkpoint_manager.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_wal_checkpoint_manager.py` | 1 | AC-2 | `tests/agent/test_wal_checkpoint_manager.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-112126 -->
