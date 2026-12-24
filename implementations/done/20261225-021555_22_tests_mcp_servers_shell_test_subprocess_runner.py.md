## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point all 3
  references in `tests/mcp_servers/shell/test_subprocess_runner.py` — the module import at `:37` and
  the two `patch.object` constant targets at `:101` (`_MAX_SUBPROCESS_COUNT`) and `:282`
  (`_MAX_WRITTEN_FILE_MB`) — from `shell_service_static_helpers` to `shell_resource_limits`.
  Assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the 3 references are at
  `tests/mcp_servers/shell/test_subprocess_runner.py:37,101,282` (verified by grep at plan time; both
  patches are constants read by `compute_effective_limits`).
- `scripts/mcp_servers/shell/shell_resource_limits.py` (seq 02) exists by this step and owns both
  constants.

## Design decisions

- N/A beyond the re-point: all three references move to the constants' new home; no behavioral choice
  remains.

## Alternatives considered

- N/A: a three-reference update leaves no design choice.

## Implementation
### Target file
`tests/mcp_servers/shell/test_subprocess_runner.py`

### Procedure
1. At `tests/mcp_servers/shell/test_subprocess_runner.py:37`, replace
   `from mcp_servers.shell import shell_service_static_helpers` with
   `from mcp_servers.shell import shell_resource_limits`; ruff rule I places it by isort order
   (`shell_resource_limits` sorts before `shell_sandbox_contract`).
2. At `:101`, replace `patch.object(shell_service_static_helpers, "_MAX_SUBPROCESS_COUNT", value)`
   with `patch.object(shell_resource_limits, "_MAX_SUBPROCESS_COUNT", value)`.
3. At `:282`, replace `patch.object(shell_service_static_helpers, "_MAX_WRITTEN_FILE_MB", 1)` with
   `patch.object(shell_resource_limits, "_MAX_WRITTEN_FILE_MB", 1)`.
4. Verify `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_subprocess_runner.py`
   returns no hit; run `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_subprocess_runner.py`.

### Method

- Mechanical re-point; both `patch.object` calls target the same constant objects in their new
  module, and `compute_effective_limits` reads them through `shell_resource_limits`' globals, so the
  runner tests' stubbing and assertions are unchanged.

### Details

- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; the pinned ceiling values are identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` — same pass count as before.
- `uv run ruff check tests/mcp_servers/shell/test_subprocess_runner.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_subprocess_runner.py` returns no
  hit; the file's tests pass and ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or pinned values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `:37` import and the `:101`/`:282` constant patches | Completed | 2026-12-25 | 2026-12-25 | Import → `shell_resource_limits` placed above `shell_sandbox_contract` (isort: `shell_resource_limits` < `shell_sandbox_contract`); both patch.object targets → `shell_resource_limits` |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 19 passed, 1 warning; ruff clean; grep for the old module: no hit — clears the mid-batch red recorded at seq 08; the shell suite is now fully green (368 passed) pending seq 10 deletion |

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
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`