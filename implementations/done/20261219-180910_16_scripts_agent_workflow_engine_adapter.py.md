## Goal

Pass the context tracker when constructing `StateStore` in the workflow adapter (`REQ-007`, assembly wiring for the workflow gate).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `StateStore` construction and the create-task call path in `scripts/agent/workflow_engine_adapter.py`.
- Out of scope: the store's forwarding (row 15); the engine itself.

## Assumptions
- The store keyword default (row 15) keeps fixtures without a tracker passing (Plan `Assumptions`).

## Design decisions

- Construction-time wiring at the adapter's `StateStore(db_config=self._ctx.cfg.db)` site (line 270); the freshness `refresh` for the workflow path runs at the guarded create-task entry (line 276) before delegating (Decision D1).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
1. At `scripts/agent/workflow_engine_adapter.py:270`, add `capacity=<context capacity attribute>.tracker` to the `StateStore` construction.
2. Before the `store.create_task` call (`scripts/agent/workflow_engine_adapter.py:276`), call the monitor's `refresh` so the recorded workflow level is fresh.

### Method
Two-line wiring: constructor keyword plus one refresh call at the guarded entry.

### Details
N/A: no adapter logic changes; `task_ops` and `StateStore` already carry the optional keyword (rows 15, and `scripts/agent/workflow/task_ops.py:44`).

## Compatibility considerations

Adapter tests construct the engine with a context that now carries the monitor attribute (row 10); the optional `capacity` default keeps fixtures without one passing (Plan `Assumptions`).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 18's wiring test (workflow gate through the adapter path).
- Phase gate: `uv run pytest tests/agent/workflow/test_workflow_engine.py -q`.

## Completion criteria

- A task created through the adapter runs inside the tracker-backed gate chain (`AC-2` for `workflow.sqlite`).

## Out of Scope

- Refresh cadence semantics (row 9); the REPL persist entry (row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Wire the tracker and the refresh call (`REQ-007`) | Completed | 2026-12-19 | 2026-12-19 | `capacity=self._ctx.capacity_monitor.tracker` at the `StateStore` construction; `capacity_monitor.refresh()` before the guarded `store.create_task` |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests are row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; `tests/agent/workflow` 255 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-007` (adapter hands the tracker to the workflow store)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`
