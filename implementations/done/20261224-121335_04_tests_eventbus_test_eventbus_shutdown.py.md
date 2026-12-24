## Goal
- Modify: add the 503, 500, and stream cases.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/eventbus/test_eventbus_shutdown.py`.

## Assumptions
- existing drain tests (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/eventbus/test_eventbus_shutdown.py`
### Procedure
- Modify: add the 503, 500, and stream cases.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A request refused during drain receives 503 and other `RuntimeError`s still answer 500.
- `REQ-002`: An SSE stream that meets the drain refusal ends without an unhandled exception.
- Design (from the Plan): `EventBusDrainingError(RuntimeError)` replaces the two bare raises, so existing `RuntimeError` matches still hold; `app.py` registers a handler returning 503. The SSE generator calls `run_with_db_lock` after the response has started, where no status can be sent; it catches the drain error and ends the stream.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- A route test under the shutdown flag asserts 503, and another asserts 500 for a plain `RuntimeError`.
- A replay test sets the flag mid-stream and sees a clean end.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-115022_ebdrain001_answer-503-while-draining.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120159_ebdrain001_answer-503-while-draining.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121335
- **Related target files**: `tests/eventbus/test_eventbus_shutdown.py`
