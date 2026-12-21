## Goal
- Add `DbSessionOps.stats()` that returns `self._service_for_call().stats()` (REQ-001), so `stats` goes through the one cached `DbMaintenanceService` like every other maintenance entry.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new method and one import name in `scripts/agent/commands/db_session_ops.py`.
- Plan: `plans/20261221-095631_cmdrev006_stats-service-instance-bypass.md`, row 1.

## Assumptions
- Verified in the Plan: `DbMaintenanceService.__init__` stores only the two configuration objects and `stats()` opens its own database connection per call, so the cached service holds no connection or state; the duplicate was an ownership defect, not a lifecycle defect.
- `scripts/agent/services/config_reload.py` does not reference the `db` or `maintenance` sections, so a reload does not make the cached service stale in a way the six existing entries do not already share.
- Order: implement this document first, then the dispatcher document (`implementations/20261221-103709_02_scripts_agent_commands_cmd_session.py.md`), then the tests.
- Compatible overlap: the cmdrev001 procedure for this file (`implementations/20261221-103043_01_scripts_agent_commands_db_session_ops.py.md`) splits `purge` into a parse step and a service call; this document adds a separate method next to `health`.
- `DbStats` is defined in `scripts/agent/services/models.py`, the module whose names this file already imports.

## Design decisions
- Place `stats` next to `health`, with the same one-line read-only docstring style, no writer slot.

## Alternatives considered
N/A: the Plan rejected adding a new owner object; the existing `DbSessionOps` seam is the owner.

## Implementation
### Target file
`scripts/agent/commands/db_session_ops.py`

### Procedure
1. Add `DbStats` to the `from agent.services.models import (...)` list, keeping the names sorted.
2. Add `def stats(self) -> DbStats:` returning `self._service_for_call().stats()` with the docstring `Return session and message counts. Read-only, no writer slot.`
3. Update the class docstring list of operations to include stats if it enumerates them.

### Method
- Mirror `health` exactly (no parameters, no `stop`).

### Details
- Do not change `_service_for_call` or the service construction semantics.

## Compatibility considerations
N/A: internal to the commands package; the `/session stats` output format is unchanged.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py -q`
- `uv run ruff check scripts/agent/commands/db_session_ops.py` and `uv run mypy scripts/agent/commands/db_session_ops.py`
- `uv run python tools/run_validation_gates.py` (the generated-reference check covers Plan UNK-01: regenerate only if it reports drift)

## Completion criteria
- `DbSessionOps.stats()` exists and delegates to the cached service; two calls build one `DbMaintenanceService`.

## Out of Scope
- `RagMaintenanceService` construction sites, service constructor internals under `scripts/agent/services/`, and the `/session stats` output format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `stats()` passthrough and the `DbStats` import | Completed | 20261221-193800 | 20261221-194131 | Changed: scripts/agent/commands/db_session_ops.py; stats() added next to health, DbStats inserted sorted in the models import, class docstring enumerates stats; citations re-verified at HEAD 1d8f105b8 (freshness exit 1, no shifts). Reference-table gate reported drift from the class docstring summary and the manifest plus generated page were regenerated per the procedure's Verification plan (unplanned fallout, committed). |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-193800 | 20261221-194131 | Gates Pass (ruff, mypy); targeted stats tests 4 passed; batch-end full suite 20304 passed, diff coverage 100%; two calls build one DbMaintenanceService confirmed by the construct-once test |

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
- **Requirement ID**: `REQ-001` (a `stats()` passthrough on the cached service)
- **Source issue**: issues/20261221-031940_cmdrev006_stats-service-instance-bypass.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095631_cmdrev006_stats-service-instance-bypass.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103709
- **Related target files**: `scripts/agent/commands/db_session_ops.py`
