## Goal
End-to-end regression tests for a failing write through the engine and adapter (REQ-001, REQ-002, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test file.
- Out of scope: production code.

## Assumptions
- The session store is an in-memory SQLite database and the workflow database is under `tmp_path`; nothing touches `/opt/llm`.

## Design decisions
- Drive `execute_turn` with a real engine, adapter and turn boundary so that the assertion holds whichever layer swallows the error.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`tests/agent/workflow/test_persistence_failure_terminal.py` (new)
### Procedure
1. Build the context, a real `AgentSession` over an in-memory database, a real `StateStore` and `WorkflowEngine`.
2. Stub only the LLM executor and inject the write failure.
### Method
One case each: failure at turn entry, failure at the final-answer write, the same with `attempt_side_effect` set, and a `RuntimeError` that is still retried.
### Details
Assert the raised type, one LLM call, no row of the turn in `messages`, and that the halt handler was not called.

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
N/A: no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/workflow/test_persistence_failure_terminal.py -q`.

## Completion criteria
- All cases pass with the change; the persistence cases fail without it.

## Out of Scope
Tool-round path (covered by its companion test).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-104839 | 20261225-104839 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-104839 | 20261225-104839 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-104839 | 20261225-104839 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-104839 | 20261225-104839 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-102333
- **Related target files**: `tests/agent/workflow/test_persistence_failure_terminal.py`
