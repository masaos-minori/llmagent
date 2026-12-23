## Goal
- Modify the `RestartBlockedError` branch of `_run_lifecycle_transition` to select the state from the outcome.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/lifecycle_router.py`.

## Assumptions
- Overlaps with the rotation (startref002) and record-ownership (startref006) Plans on the manager, the document, and the tests are compatible: they edit other statements.

## Design decisions
- Path B: adds an attribute to a public exception and touches six files.
- `RestartBlockedError` is raised only in `HttpServerLifecycleManager.restart()` (`rg`), so the optional argument breaks no caller.
- An error without an outcome maps to `EXIT_UNCONFIRMED`, the current behavior.
- The re-termination path keeps the router state `FAILED`; only the record outcome is wrong there.
- Predictable fallout check: `http_lifecycle.py` stays under the module size gate.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/lifecycle_router.py`
### Procedure
- Change the except branch (`REQ-003`, `REQ-004`; `scripts/agent/lifecycle_router.py`).
### Method
- It always sets one state.
### Details
- It always sets one state.
- `REQ-003`: `RestartBlockedError` carries the outcome, and the router sets `SIGNAL_NOT_DELIVERED` for that outcome and `EXIT_UNCONFIRMED` otherwise.
- `REQ-004`: Records stay retained until exit is confirmed, and cooldown behavior is unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-2` (`REQ-002`, `REQ-003`, `REQ-004`): A blocked restart yields a transport state and `record.state` matching the outcome, for both unconfirmed outcomes, with the record retained and no second process.

## Out of Scope
- Teardown consolidation (startref004); cooldown behavior; record retention rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: issues/20261223-002423_startref003_lifecycle-outcome-state-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013645_startref003_lifecycle-outcome-state-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124102
- **Related target files**: `scripts/agent/lifecycle_router.py`
