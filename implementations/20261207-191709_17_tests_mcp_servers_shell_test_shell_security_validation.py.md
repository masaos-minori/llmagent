## Goal
Add the startup cases that prove the contract is validated at startup: a backend that does not satisfy the required option and support set yields a posture failure, and the present/absent pins keep the fail-closed startup behavior (REQ-002, AC-3).

## Scope
**Release unit**: readiness derivation

This module is the only place the startup gate is tested today, and it patches the binary lookup only, so the new cases are the assertion target for plan row 5. No existing pin is removed.

## Assumptions
- `tests/mcp_servers/shell/test_shell_security_validation.py:34` patches `mcp_servers.shell.shell_service_static_helpers.shutil.which`; the present and absent pins must keep passing unchanged (plan Tests, AC-3).
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`) and this module has no baseline entry, so `tools/check_test_taxonomy.py` reports nothing for it; no marker is added.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 147 passed, of which this module contributes to the count; new cases add to it.
- The version-policy case asserts the reported state only, because the policy value is `UNK-01` Needs-Confirmation and the repository holds no version value.
- Cases assert the check ids plan row 3 publishes, so the emitter and the required inventory are compared through the contract, not through a literal in this file.

## Design decisions
- New cases assert the posture failure, not the runtime degradation, because `REQ-007` keeps a bind refusal distinct from a degraded state; the distinction itself is asserted by plan row 19.
- The existing pins are kept rather than rewritten, because shellmcp001 updated them for its own backend-identity rules and this Plan adds only the contract comparison (plan Assumptions, AC-13).

## Alternatives considered
- Move the contract cases into `tests/mcp_servers/shell/test_shell_sandbox_contract.py` (plan row 15): rejected, because the startup gate lives in `scripts/mcp_servers/shell/shell_service_static_helpers.py` and this module is the pin for that gate; the contract data shape stays in plan row 15.
- Assert the version comparison against the probe host's Firejail 0.9.76: rejected, because `UNK-01` is unconfirmed and AC-10 forbids copying a deployed version into the design or the assertions.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_security_validation.py`
### Procedure
1. Add the option-support case: a backend that does not provide a required element of `REQUIRED_OPTIONS` (new, plan row 4) produces a `SecurityCheckResult` for `server.sandbox_option_support` with `sandbox_option_unsupported` (plan row 1) and the gate refuses to bind (AC-3).
2. Add the version-policy case: an observed version below `MIN_SUPPORTED_VERSION` (new, plan row 4) produces the `server.sandbox_version_policy` result with `sandbox_version_below_policy` (plan row 1), asserted as a state with no literal version value.
3. Add the capability-support case for `server.capability_support` with `capability_unavailable` (plan row 1), asserting the state only while `UNK-04` is unconfirmed.
4. Keep the present and absent pins at `tests/mcp_servers/shell/test_shell_security_validation.py:34` unchanged (AC-3).
5. Name `REQ-002` in each new case so the requirement mapping is readable from the file.

### Method
New cases in an existing module; no pin removed, no fixture change, no marker added.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 5; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 3, 4, and 5 landing in plan order: the ids and codes the new cases assert do not exist before those rows.
- `tests/conftest.py` (plan row 14) changes only the exposure of the pre-shim lookup, so the patch this module relies on is unchanged.
- The pinned inventory comparison in `tests/shared/test_security_posture_contract.py` (plan row 22) must agree with the ids these cases assert.

## Security considerations
- The asserted messages carry the backend value and the state, never a path, a user name, or a host version value (AC-5, AC-10).

## Rollback considerations
N/A: remove the added cases; the existing pins are unchanged.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_security_validation.py`, `uv run mypy tests/mcp_servers/shell/test_shell_security_validation.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` (plan Validation plan), then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` (no findings).

## Completion criteria
- Startup refuses to bind for a backend that fails the required option and support set, and the refusal is asserted as a posture failure (AC-3).
- The existing present/absent pins still pass unchanged (AC-3).

## Out of Scope
- The startup implementation itself (plan row 5) and the contract constants (plan row 4).
- The startup-versus-degradation distinction, which is plan row 19.
- The published check-id inventory, which is plan row 22.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 3, 4, and 5. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 5. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit; validation runs with plan rows 15, 16, and 19. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Option set and version policy are stated by plan row 29. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-01` Needs-Confirmation: the version-policy case cannot assert a policy value, only the reported state. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/mcp_servers/shell/test_shell_security_validation.py`
