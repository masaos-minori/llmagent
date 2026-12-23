## Goal
- The `set_state` and `begin_job` docstrings name their real callers after the wiring lands (REQ-004 docstrings describe their actual callers).

## Scope
**Release unit**: job interrupt wiring
- In-Scope: two docstring texts.
- Out-of-Scope: the wiring itself (document `20261223-093838_01_scripts_agent_commands_cmd_session.py.md`).

## Assumptions
- `tests/agent/test_repl_input_controller.py` already pins the job-state interrupt and state restore, so no test change is needed here.

## Design decisions
- Docstring-only change; behavior is fixed by the sibling document (REQ-004).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`scripts/agent/repl_input_controller.py`

### Procedure
1. Rewrite the `set_state` docstring: it no longer names a shutdown-path caller; say the state is set directly by tests and by the job-state transitions.
2. Rewrite the `begin_job` docstring: it is no longer a seam; it enters the job state and routes Ctrl-C to the cancel callback.

### Method
- Text edits only; no signature or behavior change.

### Details
- Land with document 01 in the same commit so the docstrings never describe an unwired seam after the wiring lands.

## Compatibility considerations
- N/A: docstring text only.

## Security considerations
- N/A: docstring text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_repl_input_controller.py`

## Completion criteria
- Neither docstring names a caller that does not exist (Plan AC-4) and the controller tests pass.

## Out of Scope
- The controller's behavior, `handle_interrupt`, and the interrupt state model.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the two docstrings | Pending | — | — | Land with document 01 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-002440_replref006_unused-input-job-seam.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014351_replref006_unused-input-job-seam.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093838
- **Related target files**: `scripts/agent/repl_input_controller.py`
