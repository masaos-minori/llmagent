## Goal
- Give `scripts/eventbus/dlq.py` one promotion step and one maximum-failure-count query.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The promotion predicate, outbox retry rules and file format.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The promotion transaction and the failure count query are each written twice.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Keep `promote_single()` and `sweep_orphans()` and let both use one private helper for one event.

## Requirements
- `REQ-001`: One helper stamps, inserts the outbox row, commits and counts one event, with one commit per event and the inline-only warning.
- `REQ-002`: One helper reads the maximum consumer failure count for both rebuild sites.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/dlq.py` | Modify: add `_promote_event()` and `_max_failure_count()`; delete `_shared_promote()` and `_shared_promote_single()`. | A change to the transaction must be made twice today. | `REQ-001`, `REQ-002` | `scripts/eventbus/dlq.py` `_shared_promote_single` (checked in Step 2) | `tests/eventbus/test_eventbus_dlq.py` | Verified |
| `tests/eventbus/test_eventbus_dlq.py` | Modify: add a sweep test over one already-promoted and one newly promotable event. | No test mixes both in one sweep. | `REQ-001` | `test_racing_promotion_inserts_single_outbox_row` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | INV-13 and the outbox order. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `UPDATE events SET dlq_at` appears once in `dlq.py`, `rg -n _shared_promote scripts tests` returns no hit, and `tests/eventbus` passes without edits to assertions.
- `AC-2` (`REQ-002`): Both rebuild sites call the helper.

## Tests
`uv run pytest tests/eventbus -q` (`REQ-001`).

## Documentation Impact
N/A: public names and behavior are unchanged.

## Assumptions
- An UPDATE on the unique `event_id` changes at most one row.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/dlq.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_dlq.py` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
The caller passes the timestamp, so a sweep keeps one timestamp per cycle.

## Implementation steps
1. **Phase 1: dlq.py**
   - [ ] Update `scripts/eventbus/dlq.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_eventbus_dlq.py**
   - [ ] Update `tests/eventbus/test_eventbus_dlq.py` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/eventbus/dlq.py` | Unit | `uv run pytest tests/eventbus -q` | pass | Passing before the change (CI state of HEAD) |

## Risks
- **Risk**: The transaction boundary changes. → **Mitigation**: The helper keeps the same statements in the same order; the existing crash and race tests pass unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `dlq.py` | Completed | — | 20261225-201518 |  |
| 2 | Update `test_eventbus_dlq.py` | Completed | — | 20261225-201518 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-201409_01_scripts_eventbus_dlq.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-201409_02_tests_eventbus_test_eventbus_dlq.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170231_dlqpromo001_merge-duplicate-dlq-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-201403
- **Evidence revision**: d334a5bb7f5208a5d730b900e6c8f70c085c9bc2
- **Related target files**: `scripts/eventbus/dlq.py`, `tests/eventbus/test_eventbus_dlq.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/dlq.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_dlq.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/dlq.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_dlq.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/eventbus/test_eventbus_dlq.py` | 2 | AC-1 | `tests/eventbus/test_eventbus_dlq.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-201409 -->
