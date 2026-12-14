## Goal
`REQ-001`: define `StartupInterrupted(BaseException)` in `agent.shared.exceptions` so the startup modules can import it at module level.

## Scope
**Release unit**: move

## Assumptions
- The class moves verbatim; no behavior change (`BaseException` base kept per the star002 decision).
- `scripts/agent/shared/exceptions.py` imports nothing from `agent`, so the new edges are acyclic.

## Design decisions
- Keep the module a leaf: no import at all, class body is a docstring only.
- Rewrite the module docstring so it no longer says `No public exceptions`.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives; none apply at file level.

## Implementation
### Target file
`scripts/agent/shared/exceptions.py`

### Procedure
Add the class and update the module docstring in `scripts/agent/shared/exceptions.py`.

### Method
Replace the `No public exceptions.` line of the docstring with an entry naming `StartupInterrupted` (raised when a SIGINT/SIGTERM shutdown request interrupts the startup sequence); keep the four canonical-source lines (commands, services, memory, tools).

### Details
Add `class StartupInterrupted(BaseException):` with the docstring `Raised when a SIGINT/SIGTERM shutdown request interrupts the startup sequence.` and no other body, copied from `scripts/agent/startup.py:30-31`. The class and `StartupInterrupted` name already exist in `startup.py`, so Step 02 of the same release unit deletes the old definition; during this document's step both exist until the unit lands.

## Compatibility considerations
The name stays importable from `agent.startup` only through the import added by the sibling procedure; every consumer is repointed in the same release unit, so no compatibility alias is kept.

## Security considerations
N/A: no input handling, credential or permission surface changes; an import move only.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run ruff check scripts/agent/shared/exceptions.py && uv run mypy --no-namespace-packages`; the gate runner (`uv run python tools/run_validation_gates.py`) for the docstring baseline row (UNK-01 of the Plan).

## Completion criteria
- `rg "class StartupInterrupted" scripts` matches only this file after the whole unit lands.
- The module imports nothing from `agent`.
- The docstring baseline row of this file is kept or tightened as the gate dictates.

## Out of Scope
Other exception classes; any behavior change; the docs reference regeneration (done by the gate in the Plan's validation phase).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the class and rewrite the docstring | Completed | 20261214-194343 | 20261214-194343 | Implemented in this batch; validated: ruff, mypy, lint-imports, bandit; 213 targeted tests, full suite 19674 passed; two unrelated tests flaked under parallel run and pass alone; diff-cover 100% |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-194343 | 20261214-194343 | docstring baseline row: Plan UNK-01 |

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
- **Requirement ID**: `REQ-001` (define the class in the shared leaf module)
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-181800
- **Related target files**: `scripts/agent/shared/exceptions.py`
