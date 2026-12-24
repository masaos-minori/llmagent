## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point the single
  `shutil.which` patch target at `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:115`
  from `mcp_servers.shell.shell_service_static_helpers.shutil.which` to
  `mcp_servers.shell.shell_security_checks.shutil.which`. Patch-only edit; the test's assertions are
  unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`;
  `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:115` is the file's only reference to
  the old module (verified by grep at plan time; the patch is fully qualified, so the file has no
  import of the old module). The Plan's row reason cell reads "Import-path update only" although the
  single reference is this patch target — recorded here; the plan passes all checks either way.
- `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) exists by this step and imports
  `shutil` at module level, so `shell_security_checks.shutil` is a valid patch target.

## Design decisions

- N/A beyond the re-point: the patch destination is forced by the sole `shutil.which` reader
  `_sandbox_backend_error` living in the checks module; no behavioral choice remains.

## Alternatives considered

- N/A: a one-string update leaves no design choice.

## Implementation
### Target file
`tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`

### Procedure
1. At `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:115`, change the patch target
   string from `"mcp_servers.shell.shell_service_static_helpers.shutil.which"` to
   `"mcp_servers.shell.shell_security_checks.shutil.which"`.
2. Run `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` and
   `uv run ruff check tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`.

### Method

- Fully-qualified patch-string swap; the patched attribute is the same `shutil` module object the
  checks module imports, so the layer-consistency test's `resolve_executable` stubbing still works
  and every assertion is unchanged.

### Details

- The file contains no other reference to the old module: the patch is written inline as a string,
  there is no import to update, and the surrounding test logic is untouched.
- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; the stubbed `which` behavior is identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` — same pass count
  as before the re-point.
- `uv run ruff check tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` — clean.
- The AC-3 lock suite (shell + preflight + cicd consistency) runs after the deletion step (seq 10)
  and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers
  tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` returns no hit.
- The file's tests pass and ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or stubbed return values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `:115` patch target string | Completed | 2026-12-25 | 2026-12-25 | Patch target → `mcp_servers.shell.shell_security_checks.shutil.which` |
| 2 | Run the file's pytest and ruff | Completed | 2026-12-25 | 2026-12-25 | 146 passed (with the preflight file), 1 warning; ruff clean; grep for the old module: no hit |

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
- **Related target files**: `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`