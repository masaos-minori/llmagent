## Goal

- Satisfy REQ-001 and REQ-002 (split the grab-bag helper module into four concern modules with
  behavior preserved): create `scripts/mcp_servers/shell/shell_security_checks.py` (new) carrying
  the 15 checks-tree functions moved verbatim from `scripts/mcp_servers/shell/shell_service_static_helpers.py`
  — `validate_shell_security` with its frozen 9-parameter signature and check order — plus the 8
  check-id constants, the sandbox backend constants, and the moved module's `import shutil`
  (source line 16), whose sole reader `_sandbox_backend_error` (line 111) is a checks function.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The source module is unchanged since the plan-evidence HEAD `3ed3f89d0`; every line-span claim
  below resolves at that HEAD.
- `shutil` is used exactly once in the moved code (`scripts/mcp_servers/shell/shell_service_static_helpers.py:111`,
  inside `_sandbox_backend_error`), so all 10 `shutil.which` patch fixtures — string targets in 9
  test files plus the module-attribute patch at `tests/mcp_servers/shell/test_shell_health_posture.py:218`
  — follow this module.
- The checks module imports `validate_execution_identity` from the identity module (sibling seq 01)
  and `_resource_limits_error` from the limits module (sibling seq 02); neither exists as a module
  file until those procedures land, so this procedure runs after them (Plan Execution step 1).

## Design decisions

- This procedure creates `shell_security_checks` (new), the module home of the 15 moved checks,
  the check-id and sandbox backend constants, and the `shutil` import; sibling procedures import
  from it and re-point their `shutil.which` patch targets to it in their own steps.
- The posture entry point and its check tree are one concern: `validate_shell_security` calls 10
  module members (AST call graph, Plan evidence), and the sandbox backend trio
  (`_sandbox_backend_error`, `_sandbox_backend_message`, `init_sandbox`) stays together for
  cohesion — `init_sandbox`'s only dependencies live here.
- The `import shutil` travels here, not to the env module: its sole reader is a checks function, so
  the reader and the import share one namespace and every `shutil.which` patch target resolves
  against this module (round-2 verified).

## Alternatives considered

- N/A: the Plan freezes the function-to-module mapping and the checks/resource_limits edges; no new
  design analysis is needed.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_security_checks.py` (new)

### Procedure
1. Create the module with a module docstring naming the new path (house style mirrors the source
   module's header) and the imports the moved code needs: stdlib `shutil`; `Collection` and
   `Sequence` from `collections.abc`; `SecurityCheckResult`, `SecurityCheckStatus`, and the 14
   reason codes the checks tree uses (`REASON_ALLOWLIST_EMPTY`, `REASON_CAPABILITY_UNAVAILABLE`,
   `REASON_CONFIG_INVALID`, `REASON_CONTRACT_ENTRY_MISSING`, `REASON_CONTRACT_VERSION_UNSUPPORTED`,
   `REASON_CWD_NOT_VALIDATED`, `REASON_IDENTITY_NOT_APPLIED`, `REASON_NOT_APPLICABLE`, `REASON_OK`,
   `REASON_PATH_OUT_OF_BOUNDARY`, `REASON_SANDBOX_BACKEND_MISSING`,
   `REASON_SANDBOX_BACKEND_UNSUPPORTED`, `REASON_SANDBOX_OPTION_UNSUPPORTED`,
   `REASON_SANDBOX_VERSION_BELOW_POLICY`) from `shared.security.result_dto`;
   `ShellAuthorizationError` from `mcp_servers.shell.shell_models` (the `except` clause of
   `_execution_identity_check`, source line 393); `COMPILE_TIME_SUPPORT`,
   `CONTRACT_ARGS`, `MIN_SUPPORTED_VERSION`, `REQUIRED_ISOLATION_ELEMENTS`, and `REQUIRED_OPTIONS`
   from `mcp_servers.shell.shell_sandbox_contract`; and the two sibling imports
   `from mcp_servers.shell.shell_identity import validate_execution_identity` and
   `from mcp_servers.shell.shell_resource_limits import _resource_limits_error` (all verified
   against the source module's import block at
   `scripts/mcp_servers/shell/shell_service_static_helpers.py:10-47` and a scan of the 15 function
   bodies).
2. Move the sandbox backend constants verbatim: `_SANDBOX_BACKEND` (source line 91) and
   `_SANDBOX_BACKEND_MESSAGES` (lines 95-100, including the comment).
3. Move `_sandbox_backend_error` (source lines 103-113) and `_sandbox_backend_message` (lines
   116-120) verbatim.
4. Move `_check` (source lines 142-154) and the 8 check-id constants (lines 159-166, including the
   comment) verbatim.
5. Move `init_sandbox` (source lines 256-266) and `validate_shell_security` (lines 269-335)
   verbatim — the 9-parameter signature and the check order unchanged.
6. Move the four policy checks verbatim: `_path_composition_check` (source lines 338-348),
   `_cwd_policy_check` (lines 351-361), `_contract_coverage_check` (lines 364-381), and
   `_execution_identity_check` (lines 384-402).
7. Move the two error builders verbatim: `_option_support_error` (source lines 405-416) and
   `_version_policy_error` (lines 419-431).
8. Move the two state checks verbatim: `_contract_state_check` (source lines 434-453) and
   `_state_check` (lines 456-487).
9. Move `validate_sandbox_contract` (source lines 490-537) and `_sandbox_binary_check` (lines
   540-557) verbatim.
10. Run `uv run pytest tests/mcp_servers/shell/ -q` (per-extraction run), then the two companion
    test files after their step (see Companion test files).

### Method

- Verbatim move only; `_resource_limits_error` is imported, not moved (its only caller is
  `validate_shell_security`, but it reads the limits module's constants — Plan Design decision 1).
- The check order is frozen: sandbox_backend, sandbox_binary, command_allowlist, resource_limits,
  path_composition, cwd_policy, contract_coverage, execution_identity, then the sandbox contract
  tree.

### Details

- `validate_shell_security`: never raises for a policy violation — every rule becomes a
  `SecurityCheckResult` so the failure is reportable in the posture; messages carry the backend name
  and allowlist length, never allowlist entries.
- The 8 check-id constants are `CHECK_ID_PATH_COMPOSITION`, `CHECK_ID_CWD_POLICY`,
  `CHECK_ID_ALLOWLIST_CONTRACT`, `CHECK_ID_EXECUTION_IDENTITY`, `CHECK_ID_SANDBOX_CONTRACT`,
  `CHECK_ID_SANDBOX_OPTION_SUPPORT`, `CHECK_ID_SANDBOX_VERSION_POLICY`, and
  `CHECK_ID_SANDBOX_CAPABILITY_SUPPORT` (the same literals are declared in
  `scripts/shared/security/posture_contract.py`, which this module does not import).
- `init_sandbox`: the sandbox startup entry; its sole production consumer
  (`scripts/mcp_servers/shell/shell_service.py:45-49`) re-points in seq 06.

### Companion test files
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`
  - Procedure: re-point the `shutil.which` monkeypatch target string at `:37` to
    `mcp_servers.shell.shell_security_checks` (a firejail-presence fixture; the file has no import
    of the old module).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q`
    passes with no assertion change.
- `tests/mcp_servers/shell/test_shell_sandbox_contract.py`
  - Procedure: re-point the `as startup` alias import at `:17` from the old module to
    `mcp_servers.shell.shell_security_checks` — every alias use (the check-id constants, the
    `MIN_SUPPORTED_VERSION` patch at `:172`, and `validate_sandbox_contract`) is a checks-module
    member and follows automatically.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py -q` passes
    with no assertion change.

## Compatibility considerations

- Public names unchanged; the production consumers (`scripts/mcp_servers/shell/shell_server.py:86`
  for `validate_shell_security`, `scripts/mcp_servers/shell/shell_service.py:45-49` for
  `init_sandbox`) re-point in their own procedures (seq 05, 06); the docs reference at
  `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md:65` re-points in seq 26; the
  posture contract locks re-point in seq 15 and 21 plus the companions above.

## Security considerations

- N/A: verbatim move; the check order, the check-id vocabulary, and the posture contract are frozen
  and locked by `tests/mcp_servers/shell/test_shell_security_validation.py` and
  `tests/mcp_servers/shell/test_shell_health_posture.py`.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- Per-extraction: `uv run pytest tests/mcp_servers/shell/ -q` after the move (the importers still
  point at the old module until their own steps land).
- Companions: `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q` and
  `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py -q` after the companion
  step.
- Phase-2 gates: `uv run mypy scripts/mcp_servers/shell/` and `uv run ruff check
  scripts/mcp_servers/shell/`, per the Plan's Tests; the AC-3 lock suite runs at Phase 2.
- AC-1: per-function greps (`grep -rn "def <name>" scripts/mcp_servers/shell/`) show exactly one
  home for each of the 15 functions.

## Completion criteria

- `scripts/mcp_servers/shell/shell_security_checks.py` exists with exactly the 15 functions, the 8
  check-id constants, the two sandbox backend constants, and the `shutil` import, and no other
  top-level definitions.
- The per-extraction shell suite and both companion test files pass; the check order is unchanged.
- The AC-1 per-function greps show one home for each function.

## Out of Scope

- Any change to the checks' logic, the 9-parameter surface, the check order, or the check-id
  vocabulary.
- Re-pointing the other importers, tests, and docs rows (procedures seq 05, 06, 15, 21, 26) and
  deleting the old module (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `shell_security_checks.py` (new): move the constants and 15 functions plus `import shutil` verbatim | Completed | 2026-12-25 | 2026-12-25 | Created `scripts/mcp_servers/shell/shell_security_checks.py`; procedure import list corrected before implementation (added `ShellAuthorizationError` from `shell_models`, needed by `_execution_identity_check`'s `except` at source line 393) |
| 2 | Re-point the companion test files (arg_contract `:37`; sandbox_contract `:17`) | Completed | 2026-12-25 | 2026-12-25 | arg_contract patch target → `shell_security_checks.shutil.which`; sandbox_contract `as startup` alias → `shell_security_checks` (the `:172` monkeypatch reads the alias and follows) |
| 3 | Run the per-extraction shell suite and both companion test files | Completed | 2026-12-25 | 2026-12-25 | Suite 368 passed, 1 warning; companions 32 passed, 1 warning — no assertion change |
| 4 | Run mypy/ruff on `scripts/mcp_servers/shell/`; verify the AC-1 per-function greps | Completed | 2026-12-25 | 2026-12-25 | mypy clean (15 files, +2 new modules since doc 01); ruff All checks passed; AC-1 single-home state completes after seq 10 deletes the old module (plan-batch ordering) |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261224-142112_mcpsrv007_shell-helpers-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-160520_mcpsrv007_shell-helpers-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-021555
- **Related target files**: `scripts/mcp_servers/shell/shell_security_checks.py`, `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_sandbox_contract.py`