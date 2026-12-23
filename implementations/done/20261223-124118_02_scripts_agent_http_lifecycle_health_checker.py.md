## Goal
- Modify the two failure branches and the early-exit and ready paths to call public manager members, and delete the termination helper.

## Scope
**Release unit**: teardown interface
- One file: `scripts/agent/http_lifecycle_health_checker.py`.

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
`scripts/agent/http_lifecycle_health_checker.py`
### Procedure
- Replace the branches and delete the helper (`REQ-002`, `REQ-003`, `REQ-004`; `scripts/agent/http_lifecycle_health_checker.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-004`; `scripts/agent/http_lifecycle_health_checker.py`).
### Method
- They repeat the teardown and use private members.
### Details
- They repeat the teardown and use private members.
- `REQ-002`: The three sites call that method, and `_terminate_for_startup_failure` no longer exists outside it.
- `REQ-003`: `HealthChecker` accesses no underscore-prefixed member of the manager and still does not import `http_lifecycle` at runtime.
- `REQ-004`: Startup-failure messages, outcomes, retained-record behavior, and the fall-through to a fresh launch are unchanged, and `_health_poll_until_ready` keeps its name.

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
- `AC-1` (`REQ-001`, `REQ-002`): The terminate-then-report sequence appears once, in the manager method.
- `AC-2` (`REQ-003`): `rg -n 'manager\._' scripts/agent/http_lifecycle_health_checker.py` finds nothing and the module keeps its `TYPE_CHECKING`-only import.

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261223-002424_startref004_startup-failure-teardown-consolidation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013710_startref004_startup-failure-teardown-consolidation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124118
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`
