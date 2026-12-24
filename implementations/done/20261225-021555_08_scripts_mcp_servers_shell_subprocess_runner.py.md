## Goal

- Satisfy REQ-001 and AC-2 (importer update plus stale-reference fix within the grab-bag split):
  re-point the `make_preexec` import at `scripts/mcp_servers/shell/subprocess_runner.py:21` to
  `shell_resource_limits` and update the stale module mention in the line-6 dependency-direction
  docstring. Import and prose only; no logic change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the references are the docstring
  mention at `scripts/mcp_servers/shell/subprocess_runner.py:6` and the import at `:21` (verified by
  grep at plan time).
- `scripts/mcp_servers/shell/shell_resource_limits.py` (seq 02) exists by this step and exports
  `make_preexec` with its signature unchanged.

## Design decisions

- The replacement does not stay in place: isort order is `.shell_models` (`:19`) <
  `.shell_resource_limits` < `.shell_sandbox_contract` (`:20`) — `resource` sorts before `sandbox` —
  so the new import moves above the `.shell_sandbox_contract` line; ruff rule I confirms placement.
- The docstring's dependency-direction list swaps the one stale token for `shell_resource_limits`;
  the line break after the list continues onto `:7` (`shell_sandbox_contract`) and stays.

## Alternatives considered

- N/A: the Plan freezes the importer mapping; the placement is forced by isort order.

## Implementation
### Target file
`scripts/mcp_servers/shell/subprocess_runner.py`

### Procedure
1. Replace `from .shell_service_static_helpers import make_preexec` at
   `scripts/mcp_servers/shell/subprocess_runner.py:21` with
   `from .shell_resource_limits import make_preexec`, placed above the
   `from .shell_sandbox_contract import build_child_args` line (isort order).
2. Update the dependency-direction line in the module docstring at `:6` — it currently reads
   "Dependency direction: mcp_servers.shell.subprocess_runner → shell_models,
   shell_service_static_helpers," — swapping `shell_service_static_helpers` for
   `shell_resource_limits`; the `:7` continuation (`shell_sandbox_contract`) is unchanged.
3. Run `uv run pytest tests/mcp_servers/shell/ -q` and `uv run ruff check
   scripts/mcp_servers/shell/subprocess_runner.py`.

### Method

- Import swap plus docstring swap; `SubprocessRunner`'s use of `make_preexec` in the spawn path is
  unchanged, and the name resolves to the same function object the resource-limits module owns.

### Details

- `make_preexec` is the runner's only former-helper import; after this step the runner imports no
  member of the old module.
- No companion test files: the shell suite run in the procedure locks the behavior.

## Compatibility considerations

- Public names unchanged; the runner's behavior is identical (REQ-002 pure reorganization).

## Security considerations

- N/A: the preexec hook and resource-limit application are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/ -q` — same pass count as the pre-edit state (the old module
  still exists until seq 10, so nothing dangles).
- `uv run ruff check scripts/mcp_servers/shell/subprocess_runner.py` — clean (isort order confirmed).

## Completion criteria

- `grep -n shell_service_static_helpers scripts/mcp_servers/shell/subprocess_runner.py` returns no
  hit; the shell suite passes and ruff is clean.

## Out of Scope

- Any change to the spawn path, the signal-attribution mapping, or the file's other imports.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `make_preexec` import (isort position) | Completed | 2026-12-25 | 2026-12-25 | `from .shell_resource_limits import make_preexec` placed above `.shell_sandbox_contract` (`.shell_models` < `.shell_resource_limits` < `.shell_sandbox_contract`); ruff confirms |
| 2 | Update the `:6` docstring dependency line | Completed | 2026-12-25 | 2026-12-25 | Token `shell_service_static_helpers` swapped for `shell_resource_limits`; the `:7` continuation unchanged |
| 3 | Run the shell suite and ruff | Completed | 2026-12-25 | 2026-12-25 | ruff clean; grep for the old module: no hit. Suite 366 passed, 2 failed — both expected mid-batch reds: `test_shell_health_posture.py:274` (seq 15 re-points) and `test_subprocess_runner.py:282` (patches `_MAX_WRITTEN_FILE_MB` on the old module; seq 22 re-points to `shell_resource_limits`) |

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
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`