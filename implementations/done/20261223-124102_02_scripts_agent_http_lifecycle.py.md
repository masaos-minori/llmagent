## Goal
- Modify `_reterminate_recorded_failed_start` and `restart()` to pass and settle the outcome.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/http_lifecycle.py`.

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
`scripts/agent/http_lifecycle.py`
### Procedure
- Pass the outcome and use `settle()` (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/http_lifecycle.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/http_lifecycle.py`).
### Method
- Both lose the outcome.
### Details
- Both lose the outcome.
- `REQ-001`: A failed re-termination records its own outcome on the record.
- `REQ-002`: `restart()` applies the outcome with `record.settle()`.
- `REQ-003`: `RestartBlockedError` carries the outcome, and the router sets `SIGNAL_NOT_DELIVERED` for that outcome and `EXIT_UNCONFIRMED` otherwise.
- `REQ-004`: Records stay retained until exit is confirmed, and cooldown behavior is unchanged.

### Companion test files
- `tests/agent/test_http_lifecycle.py`
  - Procedure: Add re-termination and restart record cases for both outcomes.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle.py` passes.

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
- `AC-1` (`REQ-001`): After a failed re-termination with `SIGNAL_NOT_DELIVERED`, the process snapshot reports that outcome.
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261223-002423_startref003_lifecycle-outcome-state-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013645_startref003_lifecycle-outcome-state-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124102
- **Related target files**: `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle.py`
