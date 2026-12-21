## Goal
- Route `_db_session_stats` through `self._db_session_ops.stats()` and delete the then-unused `DbMaintenanceService` import (REQ-002), keeping the printed pairs and job reporting unchanged (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_db_session_stats` and one import line in `scripts/agent/commands/cmd_session.py`.
- Plan: `plans/20261221-095631_cmdrev006_stats-service-instance-bypass.md`, row 2.

## Assumptions
- Order: implement after the `db_session_ops.py` document of this Plan (`implementations/20261221-103709_01_scripts_agent_commands_db_session_ops.py.md`).
- Verified in the Plan: the only two `DbMaintenanceService(` construction sites in `scripts/` are this method and `DbSessionOps._service_for_call`; the import is used only in `_db_session_stats`.
- The `stats` dispatch entry already runs `lambda stop: self._db_session_stats()` inside `_run_maintenance_job`; only the method body changes.
- Compatible overlaps (other Plans also target this file): the cmdrev001 procedure edits the purge dispatch and adds a coroutine; the cmdrev004 procedure deletes one assert in `_session_list`. This document edits `_db_session_stats` and the import. Locate regions by text, since line numbers shift.

## Design decisions
- Keep the `write_kv` call and its three pairs (`sessions`, `messages`, `target`) exactly as they are.

## Alternatives considered
N/A: the Plan rejected adding a new owner object; the existing `DbSessionOps` seam is the owner.

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure
1. In `_db_session_stats`, replace `result = DbMaintenanceService(self._ctx.cfg.db, self._ctx.cfg.maintenance).stats()` with `result = self._db_session_ops.stats()`.
2. Delete the line `from agent.services.db_maintenance_service import DbMaintenanceService` if no other use remains (confirm with `rg -n DbMaintenanceService scripts/agent/commands/cmd_session.py`).

### Method
- After the edit, `rg "DbMaintenanceService" scripts/agent/commands/cmd_session.py` must return nothing.

### Details
- Do not change the `RagMaintenanceService` construction sites or any other dispatch entry.

## Compatibility considerations
N/A: internal to the commands package; the `/session stats` output format is unchanged.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -k stats -q`
- `uv run ruff check scripts/agent/commands/cmd_session.py` and `uv run mypy scripts/agent/commands/cmd_session.py`
- `uv run lint-imports`

## Completion criteria
- `rg "DbMaintenanceService" scripts/agent/commands/cmd_session.py` returns nothing and `/session stats` prints the same pairs.

## Out of Scope
- `RagMaintenanceService` construction sites, service constructor internals under `scripts/agent/services/`, and the `/session stats` output format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Route `_db_session_stats` through `DbSessionOps` and delete the import | Completed | 20261221-193800 | 20261221-194131 | Changed: scripts/agent/commands/cmd_session.py; _db_session_stats routes through self._db_session_ops.stats(), import deleted after rg confirmed no other use; regions located by text (line numbers shifted by the cmdrev001/004 landings); print pairs unchanged |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-193800 | 20261221-194131 | Gates Pass; rg for DbMaintenanceService in cmd_session.py returns nothing; lint-imports 10 kept; batch-end full suite 20304 passed, diff coverage 100% |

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
- **Requirement ID**: `REQ-002` (route through `DbSessionOps`, no `DbMaintenanceService` left), `REQ-003` (output unchanged)
- **Source issue**: issues/20261221-031940_cmdrev006_stats-service-instance-bypass.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095631_cmdrev006_stats-service-instance-bypass.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103709
- **Related target files**: `scripts/agent/commands/cmd_session.py`
