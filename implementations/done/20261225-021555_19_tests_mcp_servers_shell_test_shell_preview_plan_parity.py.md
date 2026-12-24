## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point the single
  `shutil.which` monkeypatch target string at `tests/mcp_servers/shell/test_shell_preview_plan_parity.py:82`
  from `mcp_servers.shell.shell_service_static_helpers.shutil.which` to
  `mcp_servers.shell.shell_security_checks.shutil.which`. Patch-only edit; the file has no import of
  the old module, and the test's assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`;
  `tests/mcp_servers/shell/test_shell_preview_plan_parity.py:82` is the file's only reference to the
  old module (verified by grep at plan time: line 82 only, a patch string, no import).
- `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) exists by this step and imports
  `shutil` at module level, so `shell_security_checks.shutil` is a valid patch target.

## Design decisions

- N/A beyond the re-point: the patch destination is forced by the sole `shutil.which` reader
  `_sandbox_backend_error` living in the checks module; no behavioral choice remains.

## Alternatives considered

- N/A: a one-string update leaves no design choice.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_preview_plan_parity.py`

### Procedure
1. At `tests/mcp_servers/shell/test_shell_preview_plan_parity.py:82`, change the patch target string
   from `"mcp_servers.shell.shell_service_static_helpers.shutil.which"` to
   `"mcp_servers.shell.shell_security_checks.shutil.which"`.
2. Verify `grep -n shell_service_static_helpers
   tests/mcp_servers/shell/test_shell_preview_plan_parity.py` returns no hit; run
   `uv run pytest tests/mcp_servers/shell/test_shell_preview_plan_parity.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_shell_preview_plan_parity.py`.

### Method

- Fully-qualified patch-string swap; the patched attribute is the same `shutil` module object the
  checks module imports, so the parity test's preview/executable stubbing still works and every
  assertion is unchanged.

### Details

- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; the stubbed `which` behavior is identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_preview_plan_parity.py -q` — same pass count as
  before.
- `uv run ruff check tests/mcp_servers/shell/test_shell_preview_plan_parity.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers
  tests/mcp_servers/shell/test_shell_preview_plan_parity.py` returns no hit; the file's tests pass and
  ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or stubbed return values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `:82` patch target string | Completed | 2026-12-25 | 2026-12-25 | Patch target → `mcp_servers.shell.shell_security_checks.shutil.which` |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 12 passed, 1 warning; ruff clean; grep for the old module: no hit |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_preview_plan_parity.py`