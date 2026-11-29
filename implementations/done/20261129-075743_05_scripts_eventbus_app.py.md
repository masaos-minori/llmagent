## Goal

Start and stop the retention maintenance task with the application lifespan and expose its state on `app.state` (REQ-002 dedicated task; AC-7 alongside `dlq_task` and `authz_sweep_task`).

## Scope
**Release unit**: retention-core

- Wires `scripts/eventbus/retention.py` into `scripts/eventbus/app.py` (Plan row 5).

## Assumptions

- The module and its coroutine exist from document 04; this document only wires them.

## Design decisions

- Follow the existing shutdown-totality pattern: `_shutdown_lifespan` already stops `authz_sweep_task` via `getattr(app.state, "authz_sweep_task", None)` (`app.py:145-148` area); the retention task is stopped with the same `getattr` + `_stop_task` pattern so test-built `SimpleNamespace` states keep working.
- The task object is created unconditionally (like `dlq_task`) but idles while `retention_enabled` is false, so lifecycle tests cover one wiring path.

## Alternatives considered

- Creating the task only when `retention_enabled` is true: rejected — two lifecycle paths for the same shutdown sequence and no startup/shutdown coverage for the enabled configuration in the default test fixtures.

## Implementation
### Target file
`scripts/eventbus/app.py`

### Procedure

- In `lifespan()` next to `app.state.dlq_task = asyncio.create_task(_dlq_loop(app))` (`app.py:100-101`), create `app.state.retention_task` (new attribute) from the document 04 maintenance coroutine.
- In `_shutdown_lifespan`, after the `authz_sweep_task` stop line, `await _stop_task(getattr(app.state, "retention_task", None), "retention_task")` before the broker shutdown and DB-close ownership proof.

### Method

- No change to the existing stop order (`dlq_task`, `authz_sweep_task`, broker, DB lock close); the retention stop is inserted between `authz_sweep_task` and broker shutdown.

### Details

- Retention state readers (document 04) are read by `health_route.py` (document 08) from the tables, not from `app.state`; only the task handle lives on `app.state`.
- Module size stays under the 24576 B gate (`app.py` 11028 B before the change).

## Compatibility considerations

- `_shutdown_lifespan` is the suite-wide lifecycle helper (`app.py:133`); existing `tests/eventbus/test_eventbus_shutdown.py` and `test_eventbus_startup.py` states lack `retention_task` (new) and stay green through the `getattr` pattern.

## Security considerations

- N/A: no new request-facing surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_retention.py tests/eventbus/test_eventbus_shutdown.py tests/eventbus/test_eventbus_startup.py -q` (AC-7: task starts and stops cleanly, shutdown awaits the in-flight cycle without deadlocking the DB lock).

## Completion criteria

- AC-7: the retention task is a separate task object started/stopped with the lifespan alongside the existing tasks; shutdown never closes the DB while a purge transaction is in flight.

## Out of Scope

- The maintenance coroutine itself (document 04) and its tests (document 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-002` (dedicated retention task lifecycle)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/app.py`
