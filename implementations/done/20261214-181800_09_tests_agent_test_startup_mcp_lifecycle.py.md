## Goal
`REQ-004`: import `StartupInterrupted` from its new location in this test file.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Every other usage of the name in the file stays; only the import changes.
- The Plan's overlap with the startuprev002 Plan on this file is compatible (import lines versus call sites).

## Design decisions
- Edit imports only; no test body changes.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives; none apply at file level.

## Implementation
### Target file
`tests/agent/test_startup_mcp_lifecycle.py`

### Procedure
Edit the import block of `tests/agent/test_startup_mcp_lifecycle.py`.

### Method
`:22-25`: the `from agent.startup import (StartupInterrupted, StartupOrchestrator,)` block. Reduce the block to `from agent.startup import StartupOrchestrator` and add `from agent.shared.exceptions import StartupInterrupted` (new), in isort order.

### Details
No test is added or removed; assertions are untouched.

## Compatibility considerations
Test-only change.

## Security considerations
N/A: no input handling, credential or permission surface changes; an import move only.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run pytest tests/agent/test_startup_mcp_lifecycle.py` and `uv run ruff check tests/agent/test_startup_mcp_lifecycle.py`; node count unchanged.

## Completion criteria
- No `from agent.startup import StartupInterrupted` remains in the file.
- The file passes with the same node count.

## Out of Scope
Test body edits; the wrapper repointing of the startuprev002 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the import | Completed | 20261214-194343 | 20261214-194343 | Implemented in this batch; validated: ruff, mypy, lint-imports, bandit; 213 targeted tests, full suite 19674 passed; two unrelated tests flaked under parallel run and pass alone; diff-cover 100% |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-194343 | 20261214-194343 | pytest and ruff of the file |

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
- **Requirement ID**: `REQ-004` (repoint the test import)
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-181800
- **Related target files**: `tests/agent/test_startup_mcp_lifecycle.py`
