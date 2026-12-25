## Goal
- Judge `Last-Event-ID` staleness against the highest issued seq and leave no pending task on a cancelled stream.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Resume-position precedence.
- **Dependencies**: N/A: none

## Background
Retention can purge every acknowledged Event. A normal SSE reconnect then sends `Last-Event-ID` against an empty table.

## Problem
- `_reject_stale_last_event_id` reads `SELECT MAX(seq)`, which always returns a row; on an empty table the value is NULL and `int(None)` raises `TypeError` (reproduced).
- Returning 0 instead would be wrong too: a client at `floor - 1` would get 412 although the seq was issued.
- `_parse_last_event_id` accepts negative numbers, which become a negative start position.
- `_live_events` cancels its two tasks only after `asyncio.wait` returns. Reproduced: cancelling the stream leaves `Queue.get` and `Event.wait` tasks pending.

## Reason for Change
A consumer that reconnects after a purge gets a server error.

## Implementation Intent
Judge staleness against the highest issued seq, read from `sqlite_sequence` (verification: `MAX(seq)` combined with `floor - 1` is not enough, because the newest Event can be purged while an older blocked one stays), and clean the tasks up in a `finally`.

## Requirements
- `REQ-001`: The 412 check compares against the highest issued seq (`sqlite_sequence`), so an empty or partly purged store does not return 500 or a false 412.
- `REQ-002`: A negative `Last-Event-ID` is ignored like other invalid values.
- `REQ-003`: `_live_events` cancels both wait tasks in `finally`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Modify `_parse_last_event_id`, `_reject_stale_last_event_id`, `_live_events`. | 500 on an empty table; tasks leak on cancel. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `scripts/eventbus/subscribe_route.py` `_get_max_seq`, `SELECT MAX(seq) FROM events`; `scripts/eventbus/schema.sql` `seq INTEGER PRIMARY KEY AUTOINCREMENT` (checked in Step 2) | `tests/eventbus/test_eventbus_replay_floor.py` | Verified |
| `tests/eventbus/test_eventbus_replay_floor.py` | Modify: add empty-store, purged-tail, negative-header, and cancel cases. | Covers the requirements. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | existing module (checked in Step 3) | itself | Verified |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify the 412 sentence. | The bound changes. | REQ-001 / AC-1 | `docs/24_eventbus/eventbus_03_dlq_operations.md` "above the current maximum" (checked in Step 3) | N/A | Verified |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify the 412 sentence. | The bound changes. | REQ-001 / AC-1 | `docs/24_eventbus/eventbus_11_replay_endpoint.md` "above the current maximum" (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/schema.sql` | `AUTOINCREMENT` keeps the highest issued seq in `sqlite_sequence`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): On an empty store, `floor - 1` subscribes and a never-issued value returns 412.
- `AC-2` (`REQ-002`): A negative header starts the stream without it.
- `AC-3` (`REQ-003`): Cancelling the generator leaves no pending task.

## Tests
- `REQ-001`: On an empty store, `floor - 1` subscribes and a never-issued value returns 412.
- `REQ-002`: A negative header starts the stream without it.
- `REQ-003`: Cancelling the generator leaves no pending task.

## Documentation Impact
Update the 412 sentence in both EventBus docs.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_replay_floor.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B (4 files).
- `sqlite_sequence` is exact. `max(MAX(seq), floor - 1)` is not: the newest Event can be purged while an older blocked one stays, which leaves both values below the issued seq. No ADR change: 412 still means never issued and the 410 floor gate (INV-20) is untouched.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_replay_floor.py` (REQ-001, REQ-002, REQ-003).
2. **Phase 2**
   - [ ] Change `docs/24_eventbus/eventbus_03_dlq_operations.md` (REQ-001).
3. **Phase 3**
   - [ ] Change `docs/24_eventbus/eventbus_11_replay_endpoint.md` (REQ-001).
4. **Phase 4**
   - [ ] Run the validation plan; hand off deployment to `skills/deploy/SKILL.md` after push (owner decides) (all requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/eventbus -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A never-used database has no `sqlite_sequence` row. → **Mitigation**: Treat the absent row as 0.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-215327 |  |
| 2 | Phase 2 | Completed | — | 20261225-215327 |  |
| 3 | Phase 3 | Completed | — | 20261225-215327 |  |
| 4 | Phase 4 | Completed | 2026-12-25 | 2026-12-25 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-215219_01_scripts_eventbus_subscribe_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-215219_03_docs_24_eventbus_eventbus_03_dlq_operations.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-215219_04_docs_24_eventbus_eventbus_11_replay_endpoint.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_ssesub001_fix-subscribe-reconnect-bound.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-215212
- **Evidence revision**: 2fea575675d8e96938929ba4238d73e326b9f61c
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/subscribe_route.py` | 1 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_replay_floor.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/subscribe_route.py` | 1 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_replay_floor.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/eventbus/subscribe_route.py` | 1 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_replay_floor.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_replay_floor.py` | 1 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_replay_floor.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_replay_floor.py` | 1 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_replay_floor.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/eventbus/test_eventbus_replay_floor.py` | 1 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_replay_floor.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/24_eventbus/eventbus_03_dlq_operations.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/24_eventbus/eventbus_11_replay_endpoint.md` | 3 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-215219 -->
