## Goal
Round completion does not swallow the persistence error while another exception is in flight (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `BaseException` path of `execute_all_tool_calls` and its companion test.
- Out of scope: the normal completion path.

## Assumptions
- Overlap with the ctxasm001 Plan is compatible: its code is already in HEAD.

## Design decisions
- A persistence error is the one completion failure that replaces the round's exception (Plan D-3); Python keeps the original as `__context__`.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/tool_runner.py`
### Procedure
1. Import `ConversationPersistenceError` from `agent.turn_persistence`.
2. Re-raise it above the generic handler around the `finish` call.
### Method
Add `except ConversationPersistenceError: raise` before `except Exception` in the inner `try`.
### Details
Keep the generic log-and-continue handler for every other completion failure.

### Companion test files
- `tests/agent/test_tool_round_completion.py`
  - Procedure: add a case where the round raises and `complete_round` raises the persistence error; assert it propagates with the round error as `__context__`.
  - Validation: `uv run pytest tests/agent/test_tool_round_completion.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
N/A: no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_round_completion.py -q`.

## Completion criteria
- The new case passes and fails without the change.

## Out of Scope
Adapter and engine handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-104834 | 20261225-104834 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-104834 | 20261225-104834 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-104834 | 20261225-104834 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-104834 | 20261225-104834 |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-102333
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_round_completion.py`
