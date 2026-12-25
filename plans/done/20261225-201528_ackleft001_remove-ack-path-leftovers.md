## Goal
- Remove the leftovers of the consumer-less ACK path.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: NACK rules and authorization.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_do_ack()` takes an unread `cfg`, carries history text, and routes import repositories inside functions.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Slim the helper and move the imports to module level.

## Requirements
- `REQ-001`: `_do_ack()` takes only used parameters and the removed-path narration is gone.
- `REQ-002`: Deferred `eventbus` imports move to the top; status codes, bodies, check order, locking, logs and metrics are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Modify: drop `cfg` and the `get_config()` call in `ack_event()`, rename `_principal` in the helper, move imports to the top. | Unused parameter and deferred imports. | `REQ-001`, `REQ-002` | `scripts/eventbus/ack_route.py` `_do_ack` (checked in Step 2) | `tests/eventbus/test_eventbus_ack_nack.py` | Verified |
| `scripts/eventbus/subscribe_route.py` | Modify: import `delivery_repo` at module level and call through the module. | Deferred import. | `REQ-002` | `scripts/eventbus/subscribe_route.py` `get_resume_position` (checked in Step 2) | `tests/eventbus/test_eventbus_replay_floor.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/eventbus/test_eventbus_replay_floor.py` | Patches `delivery_repo.get_resume_position`. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `ruff check --preview --select ARG001 scripts/eventbus/ack_route.py` is clean.
- `AC-2` (`REQ-002`): `tests/eventbus` and `uv run lint-imports` pass without weakened assertions.

## Tests
`uv run pytest tests/eventbus -q` (`REQ-001`).

## Documentation Impact
N/A: no public signature changes.

## Assumptions
- `get_config()` cannot fail for a started application, so removing the call from ACK changes no response.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/subscribe_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Keep the helper; call through the module where a test patches the source.

## Implementation steps
1. **Phase 1: ack_route.py**
   - [ ] Update `scripts/eventbus/ack_route.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: subscribe_route.py**
   - [ ] Update `scripts/eventbus/subscribe_route.py` as its target row states (`REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Unit | `uv run pytest tests/eventbus -q` | pass | Passing before the change (CI state of HEAD) |

## Risks
- **Risk**: A module-level import creates a cycle or bypasses a test patch. → **Mitigation**: `dlq` and `delivery_repo` import no route module; the subscribe route calls through the module object.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `ack_route.py` | Completed | — | 20261225-201758 |  |
| 2 | Update `subscribe_route.py` | Completed | — | 20261225-201758 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-201534_01_scripts_eventbus_ack_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-201534_02_scripts_eventbus_subscribe_route.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170231_ackleft001_remove-ack-path-leftovers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-201528
- **Evidence revision**: b37bd7174e9eb5a7850292f1d19769a4c09ab747
- **Related target files**: `scripts/eventbus/ack_route.py`, `scripts/eventbus/subscribe_route.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/ack_route.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_ack_nack.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/ack_route.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_ack_nack.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/subscribe_route.py` | 2 | AC-2 | `tests/eventbus/test_eventbus_replay_floor.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-201534 -->
