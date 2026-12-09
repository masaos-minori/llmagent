## Goal
Move the two dispatch tests that put the stand-in Writer at `critical` to `CapacityLevel.CRITICAL` (`REQ-004`, `REQ-006`; AC-4, AC-6).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `tests/mcp_servers/test_mcp_dispatch.py`.
- **Not in scope**: the dispatcher (`scripts/mcp_servers/dispatch.py`), which reads `accepts_new_operations` only.

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): the tests fail once row 1 removes `capacity.STATE_CRITICAL`.
- This file is shared with the open shellmcp005 procedures; merge individually when the procedures run.

## Design decisions
- Replace the import of the audit capacity module with `CapacityLevel`; the module uses `capacity` only for that constant.

## Alternatives considered
N/A: a two-line test edit.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`

### Procedure
1. Replace `from audit_store import capacity` with `from shared.capacity_metrics import CapacityLevel`.
2. In the two tests that call `set_capacity_state`, pass `CapacityLevel.CRITICAL`.

### Method
Edit the import and the two calls.

### Details
N/A: no other use of `capacity` exists in the module.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -v` after the release unit has landed.
- `uv run ruff format tests/mcp_servers/test_mcp_dispatch.py && uv run ruff check tests/mcp_servers/test_mcp_dispatch.py`.

## Completion criteria
- The two tests use `CapacityLevel.CRITICAL` and pass; the module imports no audit capacity constant.

## Out of Scope
- The dispatcher and other tests in the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `tests/mcp_servers/test_mcp_dispatch.py` per Implementation > Procedure | Completed | 20261209-153015 | 20261209-153015 |  |
| 2 | Run the validation commands after the release unit has landed | Completed | 20261209-153015 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-004` (dispatch gate at `critical`), `REQ-006` (tests)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`
