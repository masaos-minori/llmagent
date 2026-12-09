## Goal
Map the audit capacity state to the `audit_availability` capability state through `CapacityLevel`, keeping the meaning (`ok` to `ok`, `warning` to `degraded`, `critical` to `unavailable`, no state to `ok`) (`REQ-004`, `REQ-005`; AC-4).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `scripts/mcp_servers/health_response.py` (the function `audit_availability_state` and its import) and the companion test `tests/mcp_servers/test_health_response.py`.
- **Not in scope**: the shared level-to-capability function in the same module, which maps `critical` to `degraded` for other servers.

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): the function fails once row 1 removes `capacity.STATE_DEGRADED` and `capacity.STATE_CRITICAL`.
- `CapacityLevel` is already imported by this module, and `capacity.` is used only in `audit_availability_state`, so the `audit_store.capacity` import becomes unused and is removed.
- This file is shared with the open shellmcp005 procedures; the Plan's decision is to merge each shared file individually when the procedures run.

## Design decisions
- The audit field keeps its own rule (`critical` is `unavailable`, because the field gates side-effecting calls), so the shared level-to-capability function is not reused.

## Alternatives considered
Reuse the shared level-to-capability function: rejected, because it reports `critical` as `degraded` for other servers and would change the audit field's meaning.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`

### Procedure
1. In `audit_availability_state`, compare the client's state with `CapacityLevel.WARNING` (return `CAPABILITY_STATE_DEGRADED`) and `CapacityLevel.CRITICAL` (return `CAPABILITY_STATE_UNAVAILABLE`); any other value, including no state, returns `CAPABILITY_STATE_OK`.
2. Update the docstring: the client reports `ok` as `ok` and `warning` as `degraded`; the state names are the shared `CapacityLevel` members, so a mistyped name fails at import.
3. Remove the now unused import `from audit_store import capacity`.

### Method
Edit the function and the import only.

### Details
The unreachable-client branch (`unavailable`) and the no-state branch (`ok`) are unchanged.

### Companion test files
- `tests/mcp_servers/test_health_response.py`
  - Procedure: Remove the import `from audit_store import capacity` (the module already imports `CapacityLevel`); replace `capacity.STATE_DEGRADED` with `CapacityLevel.WARNING` and `capacity.STATE_CRITICAL` with `CapacityLevel.CRITICAL`; rename the degraded-state test to say warning; add a case that `CapacityLevel.OK` maps to `ok`.
  - Validation: `uv run pytest tests/mcp_servers/test_health_response.py -v` after the release unit has landed.

## Compatibility considerations
The reported capability states are unchanged; only the input vocabulary changes.

## Security considerations
N/A: no new data is read or reported.

## Rollback considerations
N/A: revert the commit of the release unit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_health_response.py tests/mcp_servers/test_mcp_dispatch.py -v` after the unit's last row lands.
- `uv run ruff format scripts/mcp_servers/health_response.py && uv run ruff check scripts/mcp_servers/health_response.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `PYTHONPATH=scripts uv run lint-imports`.

## Completion criteria
- `audit_availability_state` returns `ok`, `degraded`, `unavailable`, and `ok` for `ok`, `warning`, `critical`, and no state, and the module no longer imports the audit capacity module.
- The companion test pins the four cases.

## Out of Scope
- The shared level-to-capability function and every other health mapping.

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
- **Requirement ID**: `REQ-004` (audit availability mapping through `CapacityLevel`), `REQ-005` (no new import edge)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py`
