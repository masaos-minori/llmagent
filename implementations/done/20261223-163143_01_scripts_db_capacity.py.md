## Goal
- Create: new module with `StoreMeasurement`, `CapacityCollector` and their constants, moved verbatim with their imports.

## Scope
**Release unit**: move
- One file: `scripts/db/capacity.py`.

## Assumptions
- Unimplemented RAG procedures under `implementations/` (timestamps 20261222-2023*, -2054*, -2103*) edit other parts of `scripts/rag/ingestion/ingester.py`. This Plan changes one import line, so the order is free; locate the line by content.
- The collector tests stay in `tests/db/test_db_maintenance.py`; only their targets move.
- Overlap judgment: the dbref001 Plan also targets `scripts/db/maintenance.py`; sequencing dependency (recorded as `Depends on`), its one-clause removal does not contradict this move.
- The `recover_corruption` line in the `maintenance.py` maintenance-schedule docstring is removed together with the recovery claim, because the Issue places recovery in `recovery.py`.

## Design decisions
- Path B (new module). Recorded consumers of the moved names (`rg`, checked in Step 3): `agent/capacity_monitor.py`, `mcp_servers/mdq/mdq_capacity.py`, `rag/ingestion/ingester.py`, `tests/db/test_db_maintenance.py`, `tests/integration/test_capacity_policy_invariant.py`: all target rows. `db/__init__.py`: not affected (no re-export of the three names).
- Architecture: `db.capacity` imports `db.config`, `db.recovery`, `db.recovery_classification` and `shared`; nothing in `db` imports `db.capacity`, so there is no cycle and no import-contract change.
- Fallout: `maintenance.py` shrinks by the capacity section; the new module is far below 32768 B; `ingester.py` (30660 B) does not grow; no tool inventory or generated block changes.
- Operational: no schema, process or lock change; `deploy.sh` rsyncs `scripts/` with `--delete`.
- History: see the churn column of `Affected areas`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/db/capacity.py` (new)
### Procedure
- Create `scripts/db/capacity.py` from the capacity section (REQ-001).
- Run the Validation plan for `scripts/db/capacity.py` and `scripts/db/maintenance.py` (REQ-001, REQ-002, REQ-003).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/capacity.py` after commit and push; deploying is the user's decision.
### Method
- Gives capacity measurement its own module.
### Details
- Gives capacity measurement its own module.
- `REQ-001`: Move the capacity definitions and their constants to the new `scripts/db/capacity.py` with no behavior change and no re-export from `maintenance.py`.

### Companion test files
- `tests/integration/test_capacity_policy_invariant.py`
  - Procedure: Modify: import `CapacityCollector` from `db.capacity`.
  - Validation: `uv run pytest tests/integration/test_capacity_policy_invariant.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- AC-1 `rg`
- AC-2 and AC-4 `rg`
- `uv run pytest tests/db tests/agent/test_capacity_monitor.py tests/integration/test_capacity_policy_invariant.py -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): `rg -n 'Capacity(Collector|Thresholds|Level)|StoreMeasurement|_MEASURED_FIELDS|capacity_metrics' scripts/db/maintenance.py` returns nothing.

## Out of Scope
- Capacity thresholds and metrics, behavior changes, a compatibility re-export from `maintenance.py`, and re-export from `db/__init__.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-164755 | 20261223-164755 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-164755 | 20261223-164755 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-164755 | 20261223-164755 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-004401_dbref002_split-capacity-from-maintenance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022517_dbref002_split-capacity-from-maintenance.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163143
- **Related target files**: `scripts/db/capacity.py`, `tests/integration/test_capacity_policy_invariant.py`
