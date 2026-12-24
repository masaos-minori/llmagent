## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point all 9
  references in `tests/mcp_servers/shell/test_shell_health_posture.py` — the module import at `:24`
  splits into `shell_security_checks` + `shell_resource_limits` (keeping `shell_server`), the
  `CHECK_ID_*` / `shutil` / `validate_shell_security` attribute references follow to
  `shell_security_checks`, and the `_MIN_CPU_LIMIT_SEC` monkeypatch at `:274` follows to
  `shell_resource_limits`. Assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the 9 references are at
  `tests/mcp_servers/shell/test_shell_health_posture.py:24,199,205,206,207,218,274,563,576`
  (verified by grep at plan time).
- `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) and
  `scripts/mcp_servers/shell/shell_resource_limits.py` (seq 02) exist by this step: checks owns the
  four `CHECK_ID_SANDBOX_*` constants, `validate_shell_security`, and the module-level `shutil`
  import; resource_limits owns `_MIN_CPU_LIMIT_SEC` (read by `_resource_limits_error`).

## Design decisions

- The single import at `:24` becomes one isort-merged line importing the three needed modules:
  `from mcp_servers.shell import shell_resource_limits, shell_security_checks, shell_server`. The
  test's attribute-access style is preserved; only the module prefixes change.
- The `:274` monkeypatch is the one reference that moves to `shell_resource_limits` (the constant's
  new home); every other attribute reference moves to `shell_security_checks`.

## Alternatives considered

- N/A: the Plan freezes the reference mapping; the re-points are forced by the new homes.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_health_posture.py`

### Procedure
1. Replace the import at `tests/mcp_servers/shell/test_shell_health_posture.py:24` with
   `from mcp_servers.shell import shell_resource_limits, shell_security_checks, shell_server`.
2. Swap the prefix at `:199`, `:205`, `:206`, `:207` (the `CHECK_ID_*` list), `:218`
   (`shell_service_static_helpers.shutil, "which", lambda cmd: None`), `:563`
   (`validate_shell_security(...)` call), and `:576` (`CHECK_ID_SANDBOX_OPTION_SUPPORT`) from
   `shell_service_static_helpers.` to `shell_security_checks.`.
3. Swap the monkeypatch at `:274` to
   `monkeypatch.setattr(shell_resource_limits, "_MIN_CPU_LIMIT_SEC", 0)`.
4. Verify `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_shell_health_posture.py`
   returns no hit; run `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_shell_health_posture.py`.

### Method

- Mechanical prefix swap; every patched or read attribute resolves to the same object after the
  split, so the health-posture assertions observe identical values and behavior.

### Details

- The `:218` patch targets `shell_security_checks.shutil` — the same `shutil` module object the
  checks module imports — so stubbing `which` to return `None` still drives the unsupported-backend
  path.
- The bare-global `shutil.which` patch at `:382` names no module and is not a target (Plan row).
- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; the stubbed `which` behavior is identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` — all health-posture tests
  pass (same count as before).
- `uv run ruff check tests/mcp_servers/shell/test_shell_health_posture.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_shell_health_posture.py` returns
  no hit; the file's tests pass and ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or expected values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the `:24` import; swap the 8 attribute references | Completed | 2026-12-25 | 2026-12-25 | Import → `shell_resource_limits, shell_security_checks, shell_server`; CHECK_ID ×5 and `validate_shell_security` → `shell_security_checks`; `:218` shutil → `shell_security_checks.shutil`; `:274` `_MIN_CPU_LIMIT_SEC` → `shell_resource_limits` |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 28 passed, 1 warning; ruff clean; grep for the old module: no hit. This clears the mid-batch red recorded at seq 05/06/07/09 (the `:274` patch target); the remaining mid-batch red is `test_subprocess_runner.py:282` (seq 22). Follow-up at seq 10: `ruff format` collapsed the `CHECK_ID_SANDBOX_CONTRACT` subscript and the `:218` monkeypatch onto single lines (shorter module names) — formatting only, assertions unchanged |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_health_posture.py`