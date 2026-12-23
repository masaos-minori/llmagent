## Goal
- The `set_state` and `begin_job` docstrings describe real behavior after the wiring lands (REQ-004 no docstring names a caller that does not exist).

## Scope
**Release unit**: job interrupt wiring
- In-Scope: two docstring texts.
- Out-of-Scope: the wiring itself (document `20261223-093838_01_scripts_agent_commands_cmd_session.py.md`).

## Assumptions
- `tests/agent/test_repl_input_controller.py` already pins the job-state interrupt and state restore, so no test change is needed here.
- Verified at HEAD 0c9409667: `set_state` has no caller in `scripts/`, `tests/`, or `tools/`, and the controller's own transitions (`begin_turn`, `end_turn`, `begin_job`, `end_job`, `shutdown`) set the state directly without calling it. The docstring therefore names no caller.

## Design decisions
- Docstring-only change; behavior is fixed by the sibling document (REQ-004).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`scripts/agent/repl_input_controller.py`

### Procedure
1. Rewrite the `set_state` docstring: drop the caller it names (no test and no shutdown-path caller exists) and state only what the method does: the state is set directly, bypassing the turn and job transitions.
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
| 1 | Rewrite the two docstrings | Completed | 20261223-114739 | 20261223-114739 | Land with document 01 verified against source: set_state has no caller in scripts/, tests/, or tools/, so the new text names no caller; begin_job no longer calls itself a seam |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-120505 | 20261223-120646 | fast gates pass; controller plus command tests 504 passed; full run at the end of the plan batch end-of-batch full run for the plan batch: pytest Pass (uv run pytest tests/ -n logical --cov=scripts --cov-report= -m not integration and not production_paths_allowed and not repo_scan, then tests/mcp_servers/mdq/test_mdq_rag_boundary.py) and diff-cover Pass (100 percent of the 7 measured added lines in scripts/agent/commands/cmd_session.py); Files: scripts/agent/repl_input_controller.py |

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
