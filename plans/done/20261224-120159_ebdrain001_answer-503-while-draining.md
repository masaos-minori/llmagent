## Goal
- A request refused because the EventBus is draining receives 503.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `scripts/eventbus/route_helpers.py` raises `RuntimeError("eventbus shutting down: refusing new DB work")` twice.
- No `exception_handler` is registered under `scripts/eventbus/`.
- `tests/eventbus/test_eventbus_shutdown.py` asserts the exception type only.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: two bare raises and no exception handler.
- Missed by the Issue: the SSE generator reads through `run_with_db_lock` after the response started, so a handler alone cannot cover it.

## Problem
A planned shutdown looks like a server fault to publishers and consumers.

## Reason for Change
Clients cannot tell a retryable drain from a defect.

## Implementation Intent
Raise a named error for the drain refusal and map it to 503.

## Requirements
- `REQ-001`: A request refused during drain receives 503 and other `RuntimeError`s still answer 500.
- `REQ-002`: An SSE stream that meets the drain refusal ends without an unhandled exception.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/route_helpers.py` | Modify: define and raise `EventBusDrainingError`. | A bare error cannot be mapped. | REQ-001; AC-1 | two `raise RuntimeError` sites (checked in Step 2) | `tests/eventbus/test_eventbus_shutdown.py` | Verified |
| `scripts/eventbus/app.py` | Modify: register the 503 handler. | No handler exists. | REQ-001; AC-1 | application setup (checked in Step 2) | `tests/eventbus/test_eventbus_shutdown.py` | Verified |
| `scripts/eventbus/subscribe_route.py` | Modify: end the stream on the drain error. | The status is already sent there. | REQ-002; AC-2 | `run_with_db_lock` inside `_sse_gen` (checked in Step 2) | `tests/eventbus/test_eventbus_shutdown.py` | Verified |
| `tests/eventbus/test_eventbus_shutdown.py` | Modify: add the 503, 500, and stream cases. | It asserts the exception type only. | REQ-001, REQ-002; AC-1, AC-2 | existing drain tests (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify: state the 503 drain response. | Operators and clients need the retry signal. | REQ-001; AC-1 | operations document (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A route test under the shutdown flag asserts 503, and another asserts 500 for a plain `RuntimeError`.
- `AC-2` (`REQ-002`): A replay test sets the flag mid-stream and sees a clean end.

## Tests
- Status codes and stream end under the shutdown flag.

## Documentation Impact
eventbus_07 states the drain response.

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
| `scripts/eventbus/route_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/app.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/subscribe_route.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_shutdown.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`EventBusDrainingError(RuntimeError)` replaces the two bare raises, so existing `RuntimeError` matches still hold; `app.py` registers a handler returning 503. The SSE generator calls `run_with_db_lock` after the response has started, where no status can be sent; it catches the drain error and ends the stream.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/eventbus/route_helpers.py`, `scripts/eventbus/app.py`, `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_shutdown.py`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/eventbus/test_eventbus_shutdown.py tests/eventbus/test_eventbus_replay_subscribe.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A client treats 503 as fatal → **Mitigation**: 503 is the standard retryable status.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130050 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121335_01_scripts_eventbus_route_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121335_02_scripts_eventbus_app.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121335_03_scripts_eventbus_subscribe_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121335_04_tests_eventbus_test_eventbus_shutdown.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121335_05_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115022_ebdrain001_answer-503-while-draining.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120159
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/eventbus/route_helpers.py`, `scripts/eventbus/app.py`, `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_shutdown.py`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/route_helpers.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_shutdown.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/app.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_shutdown.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/subscribe_route.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_shutdown.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_shutdown.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_shutdown.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121335 -->
