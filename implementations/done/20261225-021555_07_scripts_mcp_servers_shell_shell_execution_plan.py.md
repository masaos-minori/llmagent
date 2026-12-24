## Goal

- Satisfy REQ-001 and AC-2 (importer update plus stale-reference fix within the grab-bag split):
  re-point the 4-name import at `scripts/mcp_servers/shell/shell_execution_plan.py:51-56` —
  `build_command_env`, `command_env_key_names`, and `resolve_executable` to `shell_env`,
  `compute_effective_limits` to `shell_resource_limits` — and update the stale module mention in the
  line-18-19 dependency-direction docstring. Import and prose only; no logic change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the references are the docstring
  mention at `scripts/mcp_servers/shell/shell_execution_plan.py:19` and the import block at `:51-56`
  (verified at plan time).
- `scripts/mcp_servers/shell/shell_env.py` (seq 03) and `scripts/mcp_servers/shell/shell_resource_limits.py`
  (seq 02) exist by this step and export the four names with unchanged signatures.

## Design decisions

- Isort splits the two new imports: the `shell_env` block (3 names; 100 chars on one line, so
  parenthesized across 5) moves above the `shell_error_codes` import (isort: `shell_env` <
  `shell_error_codes`), while the single-line `shell_resource_limits` import
  (`compute_effective_limits`) takes the old block's position after `shell_models`. Net line count
  below `:56` is unchanged (5 lines inserted above, 6-line block replaced by 1), so no other line
  citation into this file drifts — including `shell_execution_plan.py:227`, the CWD raise site seq 25
  re-points to.
- The docstring's dependency-direction list swaps the one stale token for the two new module names;
  the sentence's meaning ("imported by shell_service.py; reverse edge not allowed") is unchanged.

## Alternatives considered

- N/A: the Plan freezes the importer mapping; the split placement is forced by isort order.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_execution_plan.py`

### Procedure
1. Replace the block at `scripts/mcp_servers/shell/shell_execution_plan.py:51-56` with
   `from mcp_servers.shell.shell_resource_limits import compute_effective_limits`, and add
   `from mcp_servers.shell.shell_env import (build_command_env, command_env_key_names,`
   `resolve_executable)` (parenthesized, 5 lines) directly above the
   `from mcp_servers.shell.shell_error_codes import code_for_exception` line at `:42` (isort order;
   ruff rule I confirms).
2. Update the dependency-direction line in the module docstring at `:18-19` — it currently reads
   "Dependency direction: shell_execution_plan -> shell_models, shell_error_codes,
   shell_service_static_helpers, shared." — replacing the token `shell_service_static_helpers` with
   `shell_env, shell_resource_limits`; the rest of the sentence is unchanged.
3. Run `uv run pytest tests/mcp_servers/shell/ -q` and `uv run ruff check
   scripts/mcp_servers/shell/shell_execution_plan.py`.

### Method

- Import swap plus docstring swap; the plan builder's uses of the four names are unchanged, and each
  resolves to the same function object the new module owns.

### Details

- The docstring line grows past 88 characters after the swap; the file's existing `:19` already does
  (98 chars at HEAD) and the baseline ruff run is clean, so no line-length rule is enforced on this
  docstring — the minimal token swap stands.
- No companion test files: the shell suite run in the procedure locks the behavior.

## Compatibility considerations

- Public names unchanged; the plan builder's behavior is identical (REQ-002 pure reorganization).

## Security considerations

- N/A: the policy checks and denial ordering are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/ -q` — same pass count as the pre-edit state (the old module
  still exists until seq 10, so nothing dangles).
- `uv run ruff check scripts/mcp_servers/shell/shell_execution_plan.py` — clean (isort order
  confirmed).

## Completion criteria

- `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_execution_plan.py` returns no
  hit; the shell suite passes and ruff is clean.

## Out of Scope

- Any change to the plan builder's logic, the denial vocabulary, or the file's other imports.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the `:51-56` import across `shell_env` and `shell_resource_limits` | Completed | 2026-12-25 | 2026-12-25 | `shell_env` block (5 lines, parenthesized) inserted above `shell_error_codes`; `shell_resource_limits` single-line import takes the old block's position; net line count below `:56` unchanged — the `:227` CWD raise site holds (verified: `code=REASON_SYMLINK_ESCAPE` at `:227`) |
| 2 | Update the `:18-19` docstring dependency line | Completed | 2026-12-25 | 2026-12-25 | Token `shell_service_static_helpers` swapped for `shell_env, shell_resource_limits`; rest of the sentence unchanged |
| 3 | Run the shell suite and ruff | Completed | 2026-12-25 | 2026-12-25 | ruff clean; grep for the old module: no hit. Suite 367 passed, 1 failed — the same expected mid-batch red as seq 05/06 (`test_shell_health_posture.py:274`, re-pointed by seq 15) |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_execution_plan.py`