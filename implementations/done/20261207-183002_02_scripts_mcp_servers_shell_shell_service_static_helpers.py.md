## Goal
Separate the computation of a `shell_run` decision from its application, so the effective values can be reported without applying them, and expose the environment key-name view the plan consumes (REQ-003, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

Two additions to an existing module: one pure effective-limit computation and one key-name view. `set_resource_limits()` stays the applier and stays the only `setrlimit` call site.

## Assumptions
- `set_resource_limits()` applies `RLIMIT_CPU`, `RLIMIT_AS`, `RLIMIT_NOFILE`, `RLIMIT_NPROC`, `RLIMIT_FSIZE` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:398-421`) and is called from inside `make_preexec()` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:422-448`), which runs in the child, so it is the application side and stays unchanged in behavior. Corrected citations, 2026-12-09.
- `build_command_env()` already takes `base_env` as an argument, so it is a pure boundary today (`scripts/mcp_servers/shell/shell_service_static_helpers.py:499-527`); the key-name view is derived from its result, not from a second rule. Corrected citation, 2026-12-09.
- The caller-side environment filter (`ShellService._filter_env`, `scripts/mcp_servers/shell/shell_service.py:360-374`) keeps the allowlist and denylist decision, which the frozen shellmcp001 Plan owns; this row receives the already filtered mapping. Corrected citation, 2026-12-09.
- `_resource_limits_error()` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:112-128`) reads the constants at call time so the posture check reflects what `set_resource_limits()` is about to apply; after the split it keeps reading the same constants, because they remain the inputs of the new computation, so `tests/mcp_servers/shell/test_shell_security_validation.py` needs no change. Corrected citation, 2026-12-09.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed; `scripts/mcp_servers/shell/shell_service_static_helpers.py` is 100% covered and 10677 B against the 32768 B bound (plan Tests, Historical analysis). Re-baselined 2026-12-09: `uv run pytest tests/mcp_servers/shell -q` = 262 passed.
- **Step 3a correction (2026-12-09)**: `compute_effective_limits` and `command_env_key_names` are still absent from current source, so this row is still needed. Corrected citations: `set_resource_limits()` at `scripts/mcp_servers/shell/shell_service_static_helpers.py:398-421`, `make_preexec()` at `:422-448`, `is_secret_env_key()` at `:451-467`, `build_command_env()` at `:499-527`, `_resource_limits_error()` at `:112-128`, `validate_shell_security()` at `:254-308`, the constants at `:43-51`, `ShellService._filter_env` at `scripts/mcp_servers/shell/shell_service.py:360-374`.
- **Step 3a correction (2026-12-09)**: the effective-limits record this row returns cannot be declared here, because this module already imports `mcp_servers.shell.shell_models` (`:39`); it is declared in `scripts/mcp_servers/shell/shell_models.py` by plan row 3's amended responsibility (approved 2026-12-09), and this module imports it from there. The import direction stays helpers → models, so `uv run lint-imports` stays at 10 kept contracts.

## Design decisions
- The applier keeps its current signature `(max_memory_mb, timeout_sec)` and calls the new computation internally. Changing the signature would break the pins at `tests/mcp_servers/shell/test_shell_mcp_service.py:543-568` and `:569-633`, which AC-10 requires to pass unchanged. Corrected citations, 2026-12-09.
- The effective values are returned as a frozen record so the plan builder can report them without applying them; the record is the only new shape, and the applier consumes it.

## Alternatives considered
- Compute the effective values in the plan builder and keep the applier's own arithmetic: rejected, because that is a second derivation of the same numbers, which is the defect REQ-002 removes.
- Derive the key names from the request mapping instead of from the built environment: rejected, because the reported names would not be the names the applied path uses.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service_static_helpers.py`
### Procedure
1. Add `compute_effective_limits` (new): the five effective values (CPU ceiling with the floor and multiplier, address space, open-file count, subprocess count, written-file size) computed from `max_memory_mb` and `timeout_sec` without calling `resource.setrlimit` (REQ-003, AC-1).
2. Make `set_resource_limits()` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:398-421`) call `compute_effective_limits` (new) and apply the returned values, keeping the existing constants (`_CPU_LIMIT_SAFETY_MULTIPLIER`, `_MIN_CPU_LIMIT_SEC`, `_MAX_OPEN_FILE_DESCRIPTORS`, `_MAX_SUBPROCESS_COUNT`, `_MAX_WRITTEN_FILE_MB`, `_BYTES_PER_MB` at `scripts/mcp_servers/shell/shell_service_static_helpers.py:43-51`) as the inputs. Corrected citations, 2026-12-09.
3. Add `command_env_key_names` (new) that returns the sorted key names of the environment `build_command_env()` produces for the injected base environment, path, and already filtered request mapping, with no values (REQ-009, AC-6).
4. Keep `is_secret_env_key()` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:451-467`) as the single decision for which keys reach the command, and call it from the new view so the reported names are the surviving names. Corrected citation, 2026-12-09.

### Method
Two additive functions plus one internal call inside the existing applier; no signature change, no new constant, no configuration read.

### Details
- The new view returns names only. A secret-shaped key name is reported as declared, since key names are not secrets (UNK-03); the existing masker protects values (`scripts/agent/tool_approval.py:171`).
- `setrlimit` is reachable only through the applier, which the preview path never calls (REQ-005, AC-3).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: plan row 9 carries its own document for `tests/mcp_servers/shell/test_shell_mcp_service.py`, so this row has no companion.

## Compatibility considerations
- The pins at `tests/mcp_servers/shell/test_shell_mcp_service.py:543-568` (applied values) and `:569-633` (`preexec()` calling the applier) pass unchanged only if the applier's signature is unchanged; that is the condition this row keeps. Corrected citations, 2026-12-09.
- `tests/mcp_servers/shell/test_shell_command_env.py` reads the live build path and must keep passing unchanged (AC-10).
- Import direction is unchanged: this module imports no `agent` module and nothing imports it except within the shell package plus the new plan builder (plan Design, Dependency direction), so `uv run lint-imports` stays at 10 kept contracts.

## Security considerations
- Reporting key names without values is the control that keeps a credential out of the preview text (REQ-009, AC-6); the trust-boundary statement is in `docs/91_security/security_01_architecture-and-trust-boundaries.md`.
- The fail-closed sandbox rule is unaffected: `validate_shell_security()` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:254-308`) still reads the same constants, so the posture check keeps reporting the limits the applier applies (ADR-004). Corrected citation, 2026-12-09.

## Rollback considerations
N/A: remove the two added functions; the applier reverts to its own arithmetic in one commit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service_static_helpers.py`, `uv run mypy scripts/mcp_servers/shell/shell_service_static_helpers.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py tests/mcp_servers/shell/test_shell_command_env.py -q` (plan Validation plan); `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` for the new lines (`rules/toolchain.md` section 7).
- `uv run python tools/check_module_size.py`, `uv run lint-imports`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The effective values are computed without applying them, `setrlimit` is called only on the applied path, and the key-name view returns exactly the names the applied path would use (AC-1, AC-3).
- The existing helper pins pass unchanged, and the new functions are covered.

## Out of Scope
- The caller-side environment allowlist and denylist decision (frozen shellmcp001 Plan, `ShellService._filter_env`).
- Reporting the plan record per path (plan row 5).
- Raising `_DRY_RUN_TEXT_LIMIT` in `scripts/agent/tool_approval.py` (UNK-02, out of this Plan's scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-181339 | 20261209-181339 | Consumed by plan row 1; applier signature kept so the pins pass unchanged. Applied 2026-12-09. Files: scripts/mcp_servers/shell/shell_service_static_helpers.py (compute_effective_limits, build_command_env, command_env_key_names; set_resource_limits signature kept so the pins pass unchanged). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Coverage of the two new functions is asserted by plan rows 7 and 9. No test change by this row; coverage is asserted by plan rows 7 and 9. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261209-195000 | Module already 100% covered; new lines must reach 90%. ruff check/format, mypy, check_docstrings, check_module_size pass. Full-suite run pending at end of batch. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-003, REQ-005
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `scripts/mcp_servers/shell/shell_service_static_helpers.py`
