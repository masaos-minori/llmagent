## Goal

- Satisfy REQ-001 and AC-2 (importer update within the grab-bag split): re-point the
  `validate_shell_security` import at `scripts/mcp_servers/shell/shell_server.py:86` from
  `mcp_servers.shell.shell_service_static_helpers` to `mcp_servers.shell.shell_security_checks` —
  an import-only update; the call site and all behavior are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`;
  `scripts/mcp_servers/shell/shell_server.py:86` is the file's only reference to the old module
  (verified by grep at plan time).
- `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) exists by this step and exports
  `validate_shell_security` with its 9-parameter signature and check order unchanged.

## Design decisions

- The import moves above the `shell_service` import block instead of staying at `:86`: isort order is
  `shell_outcome_mapping` (`:81`) < `shell_security_checks` < `shell_service` (`:82-85`), so keeping
  the old position would break ruff rule I.

## Alternatives considered

- N/A: the Plan freezes the importer mapping; a one-import update leaves no design choice.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`

### Procedure
1. Delete the from-import at `scripts/mcp_servers/shell/shell_server.py:86`
   (`from mcp_servers.shell.shell_service_static_helpers import validate_shell_security`) and add
   `from mcp_servers.shell.shell_security_checks import validate_shell_security` directly above the
   `from mcp_servers.shell.shell_service import (` block.
2. Run `uv run pytest tests/mcp_servers/shell/ -q` and `uv run ruff check
   scripts/mcp_servers/shell/shell_server.py`.

### Method

- Import-only edit; the `validate_shell_security` call site in the server bootstrap is unchanged, and
  the name resolves to the same function object the checks module owns after the split.

### Details

- The server's startup posture enforcement (`validate_shell_security()` refusing to bind on a failed
  posture) is behaviorally identical; only the import path changes.
- No companion test files: the server's behavior is locked by the shell suite run in the procedure.

## Compatibility considerations

- Public name unchanged; the module's exported behavior is identical (REQ-002 pure reorganization).

## Security considerations

- N/A: the startup posture check's logic, parameter list, and check order are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/ -q` — same pass count as the pre-edit state (the old module
  still exists until seq 10, so nothing dangles).
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py` — clean (isort order confirmed).

## Completion criteria

- `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_server.py` returns no hit;
  the shell suite passes and ruff is clean.

## Out of Scope

- Any change to the call site, the posture check's logic, or the server's other imports.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `validate_shell_security` import (isort position) | Completed | 2026-12-25 | 2026-12-25 | Import moved above the `shell_service` block; order `shell_outcome_mapping` < `shell_security_checks` < `shell_service` confirmed by ruff |
| 2 | Run the shell suite and ruff | Completed | 2026-12-25 | 2026-12-25 | ruff clean; grep for the old module: no hit. Suite 367 passed, 1 failed — expected mid-batch red: `test_shell_health_posture.py::test_resource_limits_reports_a_constant_the_case_supplied` still patches `_MIN_CPU_LIMIT_SEC` on the old module (`:274`), which seq 15 re-points to `shell_resource_limits`; the failure disappears when seq 15 lands |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261224-142112_mcpsrv007_shell-helpers-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-160520_mcpsrv007_shell-helpers-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-021555
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`