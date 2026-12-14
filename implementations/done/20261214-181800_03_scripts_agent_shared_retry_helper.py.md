## Goal
`REQ-002`: replace the two function-local imports of `StartupInterrupted` with one module-level import.

## Scope
**Release unit**: move

## Assumptions
- The class lives in `agent.shared.exceptions` after seq 01.
- `agent.shared.exceptions` imports nothing, so a module-level import adds no cycle.

## Design decisions
- Import at the top with the other `agent.*` imports; the function-local `Logger` import at `:42-43` is not touched (owned by the startuprev005 Plan).

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives; none apply at file level.

## Implementation
### Target file
`scripts/agent/shared/retry_helper.py`

### Procedure
Edit the import block and `retry_once_with_delay` in `scripts/agent/shared/retry_helper.py`.

### Method
Add `from agent.shared.exceptions import StartupInterrupted` (new) after the `typing` import block (project import order per ruff isort); delete `from agent.startup import StartupInterrupted` at `:53` and `:58`.

### Details
Both `raise StartupInterrupted(interrupt_msg) from None` statements at `:55` and `:60` stay unchanged.

### Companion test files
- `tests/agent/test_retry_helper.py`
  - Procedure: Replace the function-local `import agent.startup` at `:192` and `:218` and the two `pytest.raises(agent.startup.StartupInterrupted)` uses at `:203` and `:233` with a module-level `from agent.shared.exceptions import StartupInterrupted` and `pytest.raises(StartupInterrupted)`.
  - Validation: `uv run pytest tests/agent/test_retry_helper.py`; node count unchanged.

## Compatibility considerations
No signature or behavior change; the raised class is the same object as before.

## Security considerations
N/A: no input handling, credential or permission surface changes; an import move only.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run ruff check scripts/agent/shared/retry_helper.py && uv run mypy --no-namespace-packages && uv run pytest tests/agent/test_retry_helper.py`.

## Completion criteria
- `rg "from agent.startup import" scripts/agent/shared/retry_helper.py` matches nothing.
- `tests/agent/test_retry_helper.py` passes.

## Out of Scope
The function-local `Logger` construction; retry semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-194343 | 20261214-194343 | Implemented in this batch; validated: ruff, mypy, lint-imports, bandit; 213 targeted tests, full suite 19674 passed; two unrelated tests flaked under parallel run and pass alone; diff-cover 100% |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-194343 | 20261214-194343 | `uv run ruff check`, `uv run mypy --no-namespace-packages`, `lint-imports` |
| 3 | Update the companion test `tests/agent/test_retry_helper.py` | Completed | 20261214-194343 | 20261214-194343 | two `import agent.startup` and two `agent.startup.StartupInterrupted` uses |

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
- **Requirement ID**: `REQ-002` (top-level import)
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-181800
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `tests/agent/test_retry_helper.py`
