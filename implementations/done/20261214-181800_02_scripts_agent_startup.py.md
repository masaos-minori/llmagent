## Goal
`REQ-001`, `REQ-003`: stop defining `StartupInterrupted` in `startup.py` and import it from `agent.shared.exceptions`; its own raise and catch sites keep working.

## Scope
**Release unit**: move

## Assumptions
- The procedure of `scripts/agent/shared/exceptions.py` (seq 01) defines the class first.
- Overlap judgment: sequencing dependency with the startuprev002, startuprev005, startuprev009 and startuprev010 Plans on this file (Plan Assumptions); this document edits only the import block and the class definition.

## Design decisions
- Use the import at module level; no re-export is relied on (`repl.py` is repointed separately).
- Do not move any other symbol.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives; none apply at file level.

## Implementation
### Target file
`scripts/agent/startup.py`

### Procedure
Delete the class and add the import in `scripts/agent/startup.py`.

### Method
Delete `class StartupInterrupted(BaseException)` and its docstring at `scripts/agent/startup.py:30-31`; add `from agent.shared.exceptions import StartupInterrupted` (new) to the import block between `agent.orchestrator` and `agent.shared.health_models` (`uv run ruff check --select I --fix scripts/agent/startup.py` fixes order).

### Details
Own uses stay unchanged: `except StartupInterrupted` at `:88`, `raise StartupInterrupted(...)` at `:103` and `:136`. No behavior change.

## Compatibility considerations
Old-style imports of the name from `agent.startup` keep working until the other documents of the unit repoint their users, because `startup.py` imports the name; the Plan's AC-3 forbids relying on that for `repl.py`.

## Security considerations
N/A: no input handling, credential or permission surface changes; an import move only.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run ruff check scripts/agent/startup.py && uv run mypy --no-namespace-packages && uv run pytest tests/agent/test_startup_rollback.py tests/agent/test_startup_component_init.py`.

## Completion criteria
- `startup.py` has no `class StartupInterrupted`; it imports the name from `agent.shared.exceptions`.
- Rollback and shutdown tests pass.

## Out of Scope
Wrapper removal, prompt-setup merge and typing edits of the other Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-194343 | 20261214-194343 | Implemented in this batch; validated: ruff, mypy, lint-imports, bandit; 213 targeted tests, full suite 19674 passed; two unrelated tests flaked under parallel run and pass alone; diff-cover 100% |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-194343 | 20261214-194343 | `uv run ruff check`, `uv run mypy --no-namespace-packages`, `lint-imports` |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (remove the definition; import from the shared module)
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-181800
- **Related target files**: `scripts/agent/startup.py`
