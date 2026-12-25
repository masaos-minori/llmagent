## Goal
No production user (REQ-002).

## Scope
**Release unit**: remove-repl-state

## Assumptions
- No other writer changes this file during the cycle.

- The Plan evidence still matches the source.

## Design decisions
- Delete or move only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/tool_loop_guard.py`
### Procedure
Delete `GUARD_HINT`, `_round_tool_names`, `_save_guard_hint`.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/test_tool_loop_guard.py`
  - Procedure: Exercise `_persist_guard_hint_payload` in the containment test.
  - Validation: `uv run pytest tests/agent/test_tool_loop_guard.py`

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent`.

## Completion criteria
The change in Procedure is in place and validation passes.

## Out of Scope
`InputRequest.prompt_kind` and `created_at`; interrupt state transitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-174316 | 20261225-174316 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-174316 | 20261225-174316 | Implemented and validated |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261225-164427_replstate001_remove-unused-repl-state.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-173105_replstate001_remove-unused-repl-state.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-173311
- **Related target files**: `scripts/agent/tool_loop_guard.py`, `tests/agent/test_tool_loop_guard.py`
