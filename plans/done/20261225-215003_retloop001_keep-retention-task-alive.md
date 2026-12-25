## Goal
- Keep the retention task alive when the state read fails, and define the purge blocker predicate once.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: DLQ and authorization sweep loops.
- **Dependencies**: N/A: none

## Background
`run_retention_cycle` documents that it raises nothing so that the task cannot crash.

## Problem
- `get_retention_state(conn)` is called before the `try`, and `retention_loop` catches only `RuntimeError`. Reproduced: `run_retention_cycle` raises `sqlite3.OperationalError`.
- `_ELIGIBLE_EVENT_SQL` and `_BLOCKED_COUNT_SQL` repeat the same blocker predicate by hand, kept equal only by a comment.

## Reason for Change
One transient lock or I/O error stops purging until restart; health then reports `retention_task_stopped`. A blocker added to one query only would purge Events that health counts as blocked.

## Implementation Intent
Move the state read under the same error handling and build both queries from one predicate constant.

## Requirements
- `REQ-001`: A `sqlite3.Error` from the state read makes `run_retention_cycle` return `RESULT_FAILED`; the failure record never changes a stored floor.
- `REQ-002`: `_ELIGIBLE_EVENT_SQL` and `_BLOCKED_COUNT_SQL` are built from one blocker predicate; eligibility is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/retention.py` | Modify `run_retention_cycle` and the two SQL constants. | The state read is outside the `try`; the predicate is duplicated. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/eventbus/retention.py` `run_retention_cycle`, `state = get_retention_state(conn)`; `retention_loop` catches `RuntimeError` only (checked in Step 2) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `tests/eventbus/test_eventbus_retention.py` | Modify: add failing-state-read cases. | Covers REQ-001. | REQ-001 / AC-1 | existing module (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/health_route.py` | Reads `last_retention_result == "failed"`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A failing state read returns `failed`, keeps the stored floor, and the next cycle purges.
- `AC-2` (`REQ-002`): The predicate appears once and existing retention tests pass.

## Tests
- `REQ-001`: A failing state read returns `failed`, keeps the stored floor, and the next cycle purges.
- `REQ-002`: The predicate appears once and existing retention tests pass.

## Documentation Impact
N/A: restores documented behaviour.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A (2 files).
- The failure record inserts the floor only for an absent row (absent means 0) and never updates it on conflict. After a rollback the stored floor equals the state that was read, so not updating it is equivalent to the former upsert. `NOT (A OR B)` equals `NOT A AND NOT B` for `EXISTS` terms.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/eventbus/retention.py`, `tests/eventbus/test_eventbus_retention.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan; hand off deployment to `skills/deploy/SKILL.md` after push (owner decides) (all requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/eventbus -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: The floor is overwritten with 0 after a failed read. → **Mitigation**: The failure upsert omits the floor from `DO UPDATE`; a test pins it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-215151 |  |
| 2 | Phase 2 | Completed | 2026-12-25 | 2026-12-25 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-215010_01_scripts_eventbus_retention.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_retloop001_keep-retention-task-alive.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-215003
- **Evidence revision**: 7960f9851db3029c42f4b7ce8d74ce34eacb9015
- **Related target files**: `scripts/eventbus/retention.py`, `tests/eventbus/test_eventbus_retention.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/retention.py` | 1 | AC-1, AC-2 | `tests/eventbus/test_eventbus_retention.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/retention.py` | 1 | AC-1, AC-2 | `tests/eventbus/test_eventbus_retention.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_retention.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_retention.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-215010 -->
