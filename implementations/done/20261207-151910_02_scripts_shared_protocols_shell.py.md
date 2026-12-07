## Goal
Align `ShellPolicy` with what the shell service actually supports and state the value contracts the execution plan consumes (REQ-009, REQ-010), so the typed policy result and the posture cannot disagree.

## Scope
**Release unit**: fail-closed posture set
Accepted backend set reduced to `firejail`; explicit value-contract validation added. No new `ShellPolicy` field.

## Assumptions
- The service supports only `firejail` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:68`), and `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` already states `none` is not permitted, so the code side is corrected and that document is not modified.
- No new field is added, which is what keeps `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` unaffected (Plan Design, consumer scan).
- The `audit_log_path` field on this file is owned by `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`; judged compatible in the Plan's Assumptions, so this row does not touch it.
- Plan-level gate recorded in the Notes cells.

## Design decisions
- Reject `none` at policy construction, matching the service and the documentation (REQ-009).
- Validation stays in `__post_init__` (`scripts/shared/protocols/shell.py:52-56`), so a constructed `ShellPolicy` is already validated and the posture is built from the same result (REQ-010).

## Alternatives considered
N/A: keeping `none` accepted would preserve the divergence the Plan removes; a runtime-only check would leave the typed result unvalidated.

## Implementation
### Target file
`scripts/shared/protocols/shell.py`
### Procedure
1. Reduce `_VALID_SANDBOX_BACKENDS` to `{"firejail"}` (`scripts/shared/protocols/shell.py:48`).
2. Add value-contract validation for the policy fields the execution plan consumes: non-negative numeric limits, non-empty string sets, and the identity fields, each raising `ValueError` with the field name.
3. Record in the module docstring which fields the normalized execution plan consumes.

### Method
Set reduction plus the existing `__post_init__` pattern extended with per-field checks; no new dataclass field.

### Details
- `_VALID_KILL_POLICIES` (`scripts/shared/protocols/shell.py:45-47`) is already closed and stays unchanged.
- The error style follows the existing `raise ValueError(f"kill_policy must be one of ...")` (`scripts/shared/protocols/shell.py:53-55`).
- Fields fixed at implementation (verified 2026-12-07): the non-empty contracts are `allowed_commands`, `cwd_allowed_dirs`, `shell_path`; the identity contract refuses `execution_user == "root"` while an empty `execution_user` (no switch) stays accepted, which is what `config/shell_mcp_server.toml:61` declares and what `tests/shared/protocols/test_shell_policy.py` pins. Numeric contracts are unchanged.

### Companion test files
- `tests/shared/protocols/test_shell_policy.py`
  - Procedure: replace the `sandbox_backend = "none"` acceptance (`tests/shared/protocols/test_shell_policy.py:32`, asserted at `:43`) with a rejection assertion, and add cases for each value contract added here (REQ-014 replaces the characterization assertion).
  - Validation: `uv run pytest tests/shared/protocols/test_shell_policy.py -q`.

## Compatibility considerations
- Consumers construct `ShellPolicy` with every field (`tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`); a rejected value changes the accepted input, not the shape, so the layer-consistency test is unaffected.
- `scripts/mcp_servers/shell/shell_service.py` and `tests/mcp_servers/shell/test_shell_command_env.py` construct the policy; both are rows of this Plan.

## Security considerations
- A policy that accepts `none` allows an unsandboxed execution path, which the documentation already forbids; the rejection closes the divergence (REQ-009).

## Rollback considerations
N/A: revert the commit (one module, no persisted state).

## Validation plan
- `uv run ruff check scripts/shared/protocols/shell.py`, `uv run mypy scripts/shared/protocols/shell.py`.
- `uv run pytest tests/shared/protocols/test_shell_policy.py -q`.
- `uv run python tools/check_docstrings.py` for the docstring change, `uv run python tools/check_test_taxonomy.py` for the companion test, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `ShellPolicy` rejects `none` and every invalid declared value (REQ-009, AC-6).
- The replaced test asserts rejection rather than pass-through (REQ-014, AC-9).

## Out of Scope
- The shell service's own backend check (row 4 of this Plan).
- `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, which is already correct.
- `audit_log_path` removal (`issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - `audit_log_path` field on this file is that Plan's; judged compatible, owner chose to proceed. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |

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
- **Requirement ID**: REQ-009 (value contracts and the accepted backend set), REQ-010 (one typed validation result serves policy and posture)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/shared/protocols/shell.py`, `tests/shared/protocols/test_shell_policy.py`
