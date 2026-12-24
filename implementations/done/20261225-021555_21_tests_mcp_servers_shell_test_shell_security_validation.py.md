## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point all 6
  references in `tests/mcp_servers/shell/test_shell_security_validation.py` — the module-docstring
  mention at `:3` and the `as startup` alias at `:19` follow to `shell_security_checks`; the
  from-import block at `:21-25` splits (`init_sandbox`/`validate_shell_security` →
  `shell_security_checks`, `resolve_executable` → `shell_env`); the shared `_WHICH_TARGET` constant
  at `:69` follows to checks; the `_MAX_SUBPROCESS_COUNT` patch at `:272` follows to
  `shell_resource_limits`; the `pwd.getpwnam` patch at `:377` follows to `shell_identity`.
  Assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the 6 references are at
  `tests/mcp_servers/shell/test_shell_security_validation.py:3,19,21-25,69,272,377` (verified by grep
  at plan time).
- The new modules exist by this step: `shell_security_checks` (seq 04) owns `init_sandbox`,
  `validate_shell_security`, the `CHECK_ID_*` constants, `MIN_SUPPORTED_VERSION`,
  `validate_sandbox_contract` (all alias uses), and the module-level `shutil`; `shell_env` (seq 03)
  owns `resolve_executable`; `shell_resource_limits` (seq 02) owns `_MAX_SUBPROCESS_COUNT`;
  `shell_identity` (seq 01) imports `pwd`.

## Design decisions

- The `:19` alias keeps its local name (`... import shell_security_checks as startup`) so the seven
  `startup.*` attribute uses stay untouched — every member they read is a checks-module member per
  the Plan row.
- The `:21-25` three-name block splits into two imports placed by isort order: `shell_env` above
  `shell_models`, and the two-name `shell_security_checks` block taking the old block's position.

## Alternatives considered

- N/A: the Plan freezes the reference mapping; the alias-name retention is the minimal edit.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_security_validation.py`

### Procedure
1. In the module docstring at `tests/mcp_servers/shell/test_shell_security_validation.py:3`, replace
   the path `scripts/mcp_servers/shell/shell_service_static_helpers.py` with
   `scripts/mcp_servers/shell/shell_security_checks.py`; the rest of the docstring is unchanged.
2. Replace the alias at `:19` with
   `from mcp_servers.shell import shell_security_checks as startup` (isort order preserved:
   `shell_sandbox_contract` < `shell_security_checks`).
3. Split the from-import block at `:21-25` into
   `from mcp_servers.shell.shell_env import resolve_executable` (placed above the `shell_models`
   import) and
   `from mcp_servers.shell.shell_security_checks import (init_sandbox, validate_shell_security,)`
   taking the old block's position (ruff rule I confirms).
4. Swap the `_WHICH_TARGET` constant at `:69` to
   `"mcp_servers.shell.shell_security_checks.shutil.which"` (its uses at `:75`, `:145`, `:223` are
   unchanged — all firejail-presence pins).
5. Swap the patch strings at `:272` to
   `"mcp_servers.shell.shell_resource_limits._MAX_SUBPROCESS_COUNT"` and at `:377` to
   `"mcp_servers.shell.shell_identity.pwd.getpwnam"`.
6. Verify `grep -n shell_service_static_helpers
   tests/mcp_servers/shell/test_shell_security_validation.py` returns no hit; run
   `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_shell_security_validation.py`.

### Method

- Mechanical re-point; the `startup` alias, the three imported names, and every patched attribute
  resolve to the same objects in their new homes, so the security-validation tests' stubbing and
  assertions are unchanged.

### Details

- The `_WHICH_TARGET` shared constant follows the `shutil.which` reader `_sandbox_backend_error` into
  checks; the three use sites keep referencing the constant, so no further edits are needed there.
- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; all stubbed behaviors and the fail-closed pins are identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` — same pass count as
  before.
- `uv run ruff check tests/mcp_servers/shell/test_shell_security_validation.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers
  tests/mcp_servers/shell/test_shell_security_validation.py` returns no hit; the file's tests pass and
  ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or stubbed return values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the docstring mention, alias, from-import split, and 3 patch strings | Completed | 2026-12-25 | 2026-12-25 | Docstring → `shell_security_checks.py`; alias → `shell_security_checks as startup` (all 7 `startup.*` uses are CHECK_ID_* constants, checks members); from-import split: `resolve_executable` → `shell_env` above `shell_models`, two-name checks block in the old position; `_WHICH_TARGET` → checks; `_MAX_SUBPROCESS_COUNT` → resource_limits; `pwd.getpwnam` → shell_identity |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 45 passed, 1 warning; ruff clean (no `--fix` needed); grep for the old module: no hit |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_security_validation.py`