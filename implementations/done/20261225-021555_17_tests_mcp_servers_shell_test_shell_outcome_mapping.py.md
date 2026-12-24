## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point both
  references in `tests/mcp_servers/shell/test_shell_outcome_mapping.py` — the module import at `:23`
  and the `_MAX_SUBPROCESS_COUNT` `patch.object` target at `:82` — from
  `shell_service_static_helpers` to `shell_resource_limits`. Assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the 2 references are at
  `tests/mcp_servers/shell/test_shell_outcome_mapping.py:23` (module import) and `:82` (constant
  patch; the Plan row notes this is a constant patch, not an import) — verified by grep at plan time.
- `scripts/mcp_servers/shell/shell_resource_limits.py` (seq 02) exists by this step and owns
  `_MAX_SUBPROCESS_COUNT` (read by `compute_effective_limits`).

## Design decisions

- N/A beyond the re-point: both references move to the constant's new home; no behavioral choice
  remains.

## Alternatives considered

- N/A: a two-reference update leaves no design choice.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_outcome_mapping.py`

### Procedure
1. At `tests/mcp_servers/shell/test_shell_outcome_mapping.py:23`, replace
   `from mcp_servers.shell import shell_service_static_helpers, subprocess_runner` with
   `from mcp_servers.shell import shell_resource_limits, subprocess_runner` (isort order unchanged:
   `shell_resource_limits` < `subprocess_runner`).
2. At `:82`, replace
   `patch.object(shell_service_static_helpers, "_MAX_SUBPROCESS_COUNT", value)` with
   `patch.object(shell_resource_limits, "_MAX_SUBPROCESS_COUNT", value)`.
3. Verify `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_shell_outcome_mapping.py`
   returns no hit; run `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_shell_outcome_mapping.py`.

### Method

- Mechanical re-point; `patch.object` targets the same constant object in its new module, so the
  helper at `:82` still pins the subprocess-count ceiling and every assertion is unchanged.

### Details

- The `:82` patch must target `shell_resource_limits` because that module's
  `compute_effective_limits` reads the constant through its own globals.
- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; the pinned ceiling value is identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q` — same pass count as
  before.
- `uv run ruff check tests/mcp_servers/shell/test_shell_outcome_mapping.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_shell_outcome_mapping.py` returns
  no hit; the file's tests pass and ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or pinned values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `:23` import and the `:82` patch target | Completed | 2026-12-25 | 2026-12-25 | Import → `shell_resource_limits, subprocess_runner`; `:82` patch.object → `shell_resource_limits` (the module whose `compute_effective_limits` reads the constant through its own globals) |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 20 passed, 1 warning; ruff clean; grep for the old module: no hit |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-142112_mcpsrv007_shell-helpers-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-160520_mcpsrv007_shell-helpers-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-021555
- **Related target files**: `tests/mcp_servers/shell/test_shell_outcome_mapping.py`