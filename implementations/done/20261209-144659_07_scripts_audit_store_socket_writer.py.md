## Goal
Make the socket client's new-operation gate compare the cached state with `CapacityLevel.CRITICAL` instead of the removed audit constant (`REQ-004`; AC-4).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `scripts/audit_store/socket_writer.py` and its companion test `tests/audit_store/test_socket_writer.py`.
- **Not in scope**: the client wrapper `scripts/audit_store/client.py`, which contains no state name and needs no change.

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): this module fails to import `capacity.STATE_CRITICAL` once row 1 removes it.
- The state arrives from JSON as a plain string; a `StrEnum` member compares equal to its string value, so the comparison with `CapacityLevel.CRITICAL` holds.

## Design decisions
- Import `CapacityLevel` from `shared.capacity_metrics` and drop the `audit_store.capacity` import, which this module uses only for that constant.

## Alternatives considered
N/A: a one-line comparison change.

## Implementation
### Target file
`scripts/audit_store/socket_writer.py`

### Procedure
1. Replace the import `from audit_store import capacity` with an import of `CapacityLevel` from `shared.capacity_metrics`.
2. In `SocketWriter.accepts_new_operations`, return `available and state != CapacityLevel.CRITICAL`.

### Method
Edit the two lines; leave the cache, the exchange, and the other methods unchanged.

### Details
`SocketWriter.capacity_state` keeps returning the string (or None) the `status` reply carried; no decision about thresholds or state names is added to the client.

### Companion test files
- `tests/audit_store/test_socket_writer.py`
  - Procedure: Replace the import `from audit_store import capacity` with `from shared.capacity_metrics import CapacityLevel`; replace `capacity.STATE_CRITICAL` with `CapacityLevel.CRITICAL` and `capacity.STATE_DEGRADED` with `CapacityLevel.WARNING` (send the string value in the stub frames, for example `CapacityLevel.CRITICAL.value`); add a parametrized case over `ok`, `warning`, and `critical` that `accepts_new_operations` is false only at `critical`.
  - Validation: `uv run pytest tests/audit_store/test_socket_writer.py -v` after the release unit has landed.

## Compatibility considerations
Reads the string values `ok`, `warning`, and `critical` from the `status` reply; a Writer that still sent the old values would read as not critical, but the Writer is replaced in the same release unit and has not been started.

## Security considerations
N/A: no new data crosses the socket.

## Rollback considerations
N/A: revert the commit of the release unit.

## Validation plan
- `uv run pytest tests/audit_store/test_socket_writer.py -v` after the unit's last row lands.
- `uv run ruff format scripts/audit_store/socket_writer.py && uv run ruff check scripts/audit_store/socket_writer.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `PYTHONPATH=scripts uv run lint-imports`.

## Completion criteria
- `SocketWriter` refuses new operations exactly when the cached state is `critical` and imports no audit capacity constant.
- The companion test pins the three levels.

## Out of Scope
- `scripts/audit_store/client.py` and the Writer server.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-153015 | 20261209-153015 |  |
| 2 | Update the companion test per its procedure | Completed | 20261209-153015 | 20261209-153015 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) after the release unit has landed | Completed | 20261209-153015 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-004` (client compares against `CapacityLevel`)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`
