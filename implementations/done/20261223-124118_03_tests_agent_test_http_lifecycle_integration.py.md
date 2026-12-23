## Goal
- Modify the confirmed failed-start release case to the public name.

## Scope
**Release unit**: teardown interface
- One file: `tests/agent/test_http_lifecycle_integration.py`.

## Assumptions
- No test patches `_terminate_for_startup_failure` or `_mark_health_checked` (`rg` found none).
- The overlaps with the other lifecycle Plans (startref002, startref003, startref006) are compatible: they change statements that this Plan moves without changing their effect; implement this Plan after them or rebase the moved blocks.

## Design decisions
- Path B: renames members that another module calls.
- Option chosen: a small public interface on the manager (`teardown_failed_start`, `raise_startup_failure`, `mark_health_checked`). The poll loop keeps its control flow, so existing tests keep their entry point.
- Alternative: the health checker returns why polling ended and the manager tears down. Rejected: it changes the loop contract and more tests for the same result.
- `_raise_startup_failure_unconfirmed` stays private; only the teardown method uses it.
- Method contract: inputs are the server key, process, reason, termination timeout, and `raise_on_confirmed`; it records the outcome; it returns only for a confirmed exit with `raise_on_confirmed=False`.
- Consumer scan (`rg`): renamed members are called only by the manager, the health checker, and one integration test.
- Predictable fallout check: `http_lifecycle.py` grows by moved lines and stays far below 32768 B.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/test_http_lifecycle_integration.py`
### Procedure
- Update the call (`REQ-003`; `tests/agent/test_http_lifecycle_integration.py`).
### Method
- It calls the renamed member.
### Details
- It calls the renamed member.
- `REQ-003`: `HealthChecker` accesses no underscore-prefixed member of the manager and still does not import `http_lifecycle` at runtime.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle*.py tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_lifecycle.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-3` (`REQ-004`): Lifecycle and health-check tests pass, including the confirmed re-termination fall-through.

## Out of Scope
- Poll timings, readiness rules, termination semantics, and `SubprocessLauncher.handle_getpgid_failure()`.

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261223-002424_startref004_startup-failure-teardown-consolidation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013710_startref004_startup-failure-teardown-consolidation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124118
- **Related target files**: `tests/agent/test_http_lifecycle_integration.py`
