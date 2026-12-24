## Goal

- Satisfy REQ-001 and AC-2 (importer update within the grab-bag split): re-point the from-import at
  `scripts/mcp_servers/shell/shell_service.py:45-49` so `identity_child_vars` and
  `validate_execution_identity` come from `shell_identity` and `init_sandbox` from
  `shell_security_checks` — an import-only update; the three call sites and all behavior are
  unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`;
  `scripts/mcp_servers/shell/shell_service.py:45-49` is the file's only reference to the old module
  (verified by grep at plan time).
- `scripts/mcp_servers/shell/shell_identity.py` (seq 01) and `scripts/mcp_servers/shell/shell_security_checks.py`
  (seq 04) exist by this step and export the three names with unchanged signatures.

## Design decisions

- The one 3-name block splits into two relative imports replacing it in place —
  `.shell_identity` and `.shell_security_checks` both sort before `.subprocess_runner` (the file's
  next relative import), so the relative block's isort order is preserved; ruff rule I confirms.
- The replacement shrinks the block from 5 lines to 2 (a -3 line shift for everything below). This
  is benign: the only live line citation into `shell_service.py` is `shell_error_codes.py:115`'s
  `shell_service.py:403`, which is already out of range at HEAD (341-line file) and is re-pointed by
  seq 25 to its actual target; the archived `plans/done/` citations are historical records, out of
  scope.

## Alternatives considered

- N/A: the Plan freezes the importer mapping; a two-import update leaves no design choice.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`

### Procedure
1. Replace the `from .shell_service_static_helpers import (...)` block at
   `scripts/mcp_servers/shell/shell_service.py:45-49` with
   `from .shell_identity import identity_child_vars, validate_execution_identity` and
   `from .shell_security_checks import init_sandbox` (the relative form matches the file's existing
   import style; ruff's I rule confirms placement).
2. Run `uv run pytest tests/mcp_servers/shell/ -q` and `uv run ruff check
   scripts/mcp_servers/shell/shell_service.py`.

### Method

- Import-only edit; the `identity_child_vars`, `init_sandbox`, and `validate_execution_identity` call
  sites in the service resolve to the same function objects the new modules own, so all behavior is
  unchanged.

### Details

- The service remains the sole production consumer of the identity pair and of `init_sandbox`; no
  other importer changes are needed for these three names (seq 05 re-points `validate_shell_security`
  for the server, seq 16 re-points the test aliases).
- No companion test files: the shell suite run in the procedure locks the behavior.

## Compatibility considerations

- Public names unchanged; the module's behavior is identical (REQ-002 pure reorganization).

## Security considerations

- N/A: the identity validation and sandbox startup logic are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/ -q` — same pass count as the pre-edit state (the old module
  still exists until seq 10, so nothing dangles).
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py` — clean (isort order confirmed).

## Completion criteria

- `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_service.py` returns no hit;
  the shell suite passes and ruff is clean.

## Out of Scope

- Any change to the call sites, the service logic, or the file's other imports.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the `:45-49` relative import block with the two new imports | Completed | 2026-12-25 | 2026-12-25 | Block replaced with `from .shell_identity import identity_child_vars, validate_execution_identity` and `from .shell_security_checks import init_sandbox`; relative order `.shell_identity` < `.shell_security_checks` < `.subprocess_runner` confirmed by ruff; -3 line shift as the doc predicted |
| 2 | Run the shell suite and ruff | Completed | 2026-12-25 | 2026-12-25 | ruff clean; grep for the old module: no hit. Suite 367 passed, 1 failed — the same expected mid-batch red as seq 05 (`test_shell_health_posture.py:274` patch target, re-pointed by seq 15) |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`