## Goal
`REQ-002`: replace the five function-local imports of `StartupInterrupted` with one module-level import.

## Scope
**Release unit**: move

## Assumptions
- The startuprev003 Plan lands after this one and edits the method bodies; this document edits import lines and the removed local import statements only.
- Overlap judgment recorded in the Plan: sequencing dependency with startuprev003 and startuprev005.

## Design decisions
- Remove the local imports by deleting their statements and the blank lines they leave; do not restructure the methods.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives; none apply at file level.

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`

### Procedure
Edit the import block and five method bodies of `scripts/agent/startup_mcp_starter.py`.

### Method
Add `from agent.shared.exceptions import StartupInterrupted` (new) to the `agent.*` import block (after `agent.output_tags`, before `agent.secrets_masker`; ruff isort fixes order); delete the local imports at `:66`, `:70`, `:84`, `:148` and `:192`.

### Details
Raise and catch sites stay unchanged: `raise StartupInterrupted(...)` at `:72`, `:86`, `:150`, `:194` and `except StartupInterrupted` at `:97`.

### Companion test files
- `tests/agent/test_startup_mcp_starter.py`
  - Procedure: Replace `from agent.startup import StartupInterrupted` at `:491` with `from agent.shared.exceptions import StartupInterrupted`; add a test `test_module_imports_without_agent_startup` (new) that runs `sys.executable -I -c "import agent.startup_mcp_starter"` in a subprocess with `PYTHONPATH` set to the `scripts` directory and asserts exit code 0 (T-003 of the Plan).
  - Validation: `uv run pytest tests/agent/test_startup_mcp_starter.py`; the new node passes, existing nodes unchanged.

## Compatibility considerations
No behavior change; `agent.startup` is no longer imported (lazily) from this module.

## Security considerations
N/A: no input handling, credential or permission surface changes; an import move only.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run ruff check scripts/agent/startup_mcp_starter.py && uv run mypy --no-namespace-packages && uv run pytest tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`.

## Completion criteria
- `rg "from agent.startup import" scripts/agent/startup_mcp_starter.py` matches nothing.
- The cycle-guard test passes: `agent.startup_mcp_starter` imports in a clean interpreter without `agent.startup`.

## Out of Scope
The duplicated guards and probe code (startuprev003); any retry change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-194343 | 20261214-194343 | Implemented in this batch; validated: ruff, mypy, lint-imports, bandit; 213 targeted tests, full suite 19674 passed; two unrelated tests flaked under parallel run and pass alone; diff-cover 100% |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-194343 | 20261214-194343 | `uv run ruff check`, `uv run mypy --no-namespace-packages`, `lint-imports` |
| 3 | Update the companion test `tests/agent/test_startup_mcp_starter.py` | Completed | 20261214-194343 | 20261214-194343 | repoint `:491`; add the cycle-guard test |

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
- **Requirement ID**: `REQ-002` (top-level import); `REQ-004` (cycle guard, companion)
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-181800
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`
