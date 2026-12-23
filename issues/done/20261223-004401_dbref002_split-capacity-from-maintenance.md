# Move capacity measurement out of db/maintenance.py

## Priority
Low

## Summary
`maintenance.py` also holds the capacity collector, a separate responsibility, and is close to the module size limit.

## Background
`Explicit in code`: `_MEASURED_FIELDS`, `StoreMeasurement` and `CapacityCollector` live at the end of `scripts/db/maintenance.py`. Consumers are `agent/capacity_monitor.py`, `mcp_servers/mdq/mdq_capacity.py`, `rag/ingestion/ingester.py` and tests. The file is 29581 B against a 32768 B limit. Its module docstring also mentions recovery, which lives in `recovery.py`.

Verification (2026-12-23, adversarial re-check): Confirmed. `scripts/db/maintenance.py` is 29581 B (3187 B below the limit). No plan requires the collector to stay there: `plans/done/20261219-160356_capthr001_apply-capacity-thresholds-activation.md` only reuses it. `db/__init__.py` does not re-export the three names, and no `docs/` file names `maintenance.py` as the collector's home. Tests patch `db.maintenance.run_integrity_check`, `db.maintenance.shutil.disk_usage` and `db.maintenance.time.monotonic` for the collector; these targets must move with it.

## Problem
Two unrelated responsibilities share a module that has little room left.

## Reason for Change
The next maintenance change is likely to hit the size gate.

## Implementation Intent
Create `db/capacity.py`, move the collector, update importers, and correct the docstring.

## Target Files or Areas
- `scripts/db/maintenance.py`
- `scripts/db/capacity.py`
- `scripts/agent/capacity_monitor.py`
- `scripts/mcp_servers/mdq/mdq_capacity.py`
- `scripts/rag/ingestion/ingester.py`
- `tests/db/test_db_maintenance.py`
- `tests/integration/test_capacity_policy_invariant.py`

## Required Changes
- Move the three definitions to `db/capacity.py`.
- Update every importer, and repoint the `db.maintenance.*` patch targets that belong to the collector tests.
- Fix the `maintenance.py` docstring and the `mdq_capacity.py` docstring that names `db.maintenance.CapacityCollector`.

## Constraints
- No behavior change.
- No compatibility re-export from `maintenance.py`.

## Acceptance Criteria
- `maintenance.py` contains no capacity code.
- All consumers import from the new module.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`. Also run the capacity tests under `tests/agent` and `tests/integration`.

## Documentation Impact
N/A: no `docs/` file names the collector's module (searched 2026-12-23)

## Out of Scope
- Capacity thresholds and metrics.

## Dependencies
- `issues/20261223-004400_dbref001_purge-archives-dead-except.md`, `issues/20261223-004402_dbref003_retention-delete-duplication.md`, `issues/20261223-004403_dbref004_private-helper-cross-imports.md` also edit `maintenance.py`; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Move code verbatim.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004401
- **Related target files**: `scripts/db/maintenance.py`, `scripts/db/capacity.py`, `scripts/agent/capacity_monitor.py`, `scripts/mcp_servers/mdq/mdq_capacity.py`, `scripts/rag/ingestion/ingester.py`, `tests/db/test_db_maintenance.py`, `tests/integration/test_capacity_policy_invariant.py`
