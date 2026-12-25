## Goal
A stage that raises the persistence error runs once and the error propagates unchanged (REQ-001, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one `except` clause in the retry loop.
- Out of scope: retry policy values and every other failure kind.

## Assumptions
- `agent.turn_persistence` imports nothing from `agent.workflow`, so importing the error class adds no cycle.

## Design decisions
- Terminal by exception class, placed beside the existing halt passthrough; no new `retry_on` setting.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`
### Procedure
1. Import `ConversationPersistenceError` from `agent.turn_persistence`.
2. In `_run_stage_with_retry`, re-raise it before the generic handler.
### Method
Add `except ConversationPersistenceError: raise` directly after `except WorkflowHaltError: raise`.
### Details
The status writer around the stages already records `failed` for a propagated exception, once.

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
N/A: no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run lint-imports`.

## Completion criteria
- One execute attempt and one LLM call on a failed write; existing workflow tests pass.

## Out of Scope
Adapter and tool-round handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-104823 | 20261225-104823 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-104823 | 20261225-104823 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-104823 | 20261225-104823 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-104823 | 20261225-104823 |  |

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
- **Requirement ID**: REQ-001, REQ-004
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-102333
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
