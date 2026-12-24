## Goal
- Remove dead code and correct the comments about heartbeats in the live subscribe loop.

## Priority
Low

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: The timeout behaviour itself.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_live_events` assigns `_last_activity_time` and never reads it. Its comment and the docstring of `test_subscribe_heartbeat_resets_idle_timeout` say a heartbeat resets the idle timeout, but the code measures only the last event. `eventbus_07_configuration-and-operations.md` documents the code behaviour. `getattr(cfg, "sse_idle_timeout", ...)` is also redundant: the dataclass declares the field.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Remove the dead assignment and state the documented behaviour.

## Requirements
- `REQ-001`: The live loop holds no unused variable and reads `cfg.sse_idle_timeout` directly.
- `REQ-002`: A test asserts that heartbeats do not extend the idle timeout.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Modify: clean up `_live_events`. | The behaviour or structure is here. | REQ-001 | `_last_activity_time` is assigned once and never read in `scripts/eventbus/subscribe_route.py` (checked in Step 3) | `tests/eventbus/test_eventbus_subscribe.py` | Verified |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify: rename and tighten the heartbeat test. | It pins the change. | REQ-002 | `test_subscribe_heartbeat_resets_idle_timeout` asserts only `elapsed < 2.0` in `tests/eventbus/test_eventbus_subscribe.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The live loop holds no unused variable and reads `cfg.sse_idle_timeout` directly.
- `AC-2` (`REQ-002`): A test asserts that heartbeats do not extend the idle timeout.

## Tests
Existing subscribe tests; ruff, mypy, pytest. (REQ-001, REQ-002)

## Documentation Impact
Regenerate references and manifests with `tools/generate_reference_table.py` when a documented symbol changes; otherwise no document change.

## Assumptions
- N/A: none

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | none | none | none | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
No behaviour change.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/eventbus/subscribe_route.py` (REQ-001)
   - [ ] Edit `tests/eventbus/test_eventbus_subscribe.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

## Risks
- **Risk**: a refactor changes check order or a message → **Mitigation**: existing tests stay unchanged and pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change | In Progress | — | — |  |
| 2 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-000121_01_scripts_eventbus_subscribe_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000121_02_tests_eventbus_test_eventbus_subscribe.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235805_ssecomment001_sse-idle-timeout-dead-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235940
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_subscribe.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/eventbus/subscribe_route.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_subscribe.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `tests/eventbus/test_eventbus_subscribe.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_subscribe.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000121 -->
