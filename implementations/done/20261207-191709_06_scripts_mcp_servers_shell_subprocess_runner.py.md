## Goal
Build the child arguments from the declared contract instead of from the literal prefix, so the executed process is the process the contract describes and no isolation argument can be dropped (REQ-001, REQ-010, AC-1).

## Scope
**Release unit**: readiness derivation

The change is limited to argument construction. Termination, outcome mapping, and the timeout path are owned by the frozen shellmcp002 Plan and are not touched.

## Assumptions
- `build_argv()` (`scripts/mcp_servers/shell/subprocess_runner.py`) calls `build_child_args` (new, plan row 4) and keeps the same behavior for a non-`firejail` backend: the runner returns the vector unchanged when the service did not select the sandbox.
- The runner takes the contract as an argument, as the backend and limits already are (lines 29-35), so the module performs no contract lookup and reads no configuration.
- `create_subprocess_exec` stays at line 67 with no `shell=True` (`REQ-010`, plan Background), so the contract arguments are executed directly.
- The existing 7 recorded tests in `tests/mcp_servers/shell/test_subprocess_runner.py` (line 23 imports `SubprocessRunner`) must keep passing; the argument assertion is plan row 18.

## Design decisions
- The runner is a consumer, not an owner: the argument set comes from `scripts/mcp_servers/shell/shell_sandbox_contract.py` (plan row 4), so the contract has exactly one definition and the runner cannot add or remove an element.
- No mechanism is chosen here. The host-path isolation mechanism is `UNK-06` and depends on `UNK-04`, so the runner executes whatever the contract declares and does not hardcode `--exclude`, `--bind`, or a Landlock option.

## Alternatives considered
- Keep the literal prefix and validate it against the contract: rejected, because AC-1 requires the executed arguments to come from the contract, and a validated literal can still drift from the contract it is compared with.
- Pass the arguments as a per-request value: rejected, because the contract is a service-level constant and a request-supplied argument set would let the model choose the isolation elements.

## Implementation
### Target file
`scripts/mcp_servers/shell/subprocess_runner.py`
### Procedure
1. Accept the contract argument set as a constructor argument alongside `sandbox_backend`, the limits, and `exec_uid`/`exec_gid` (lines 29-35).
2. Replace the literal prefix in `build_argv()` (lines 36-40) with the list `build_child_args` (new, plan row 4) returns for the authorized CWD.
3. Keep the non-`firejail` branch behavior unchanged, and keep `run_subprocess()` and `kill_timed_out_process()` unchanged (lines 42-70).

### Method
Construction change only: one argument and one call; no process, signal, or outcome behavior changes.

### Details
- No isolation argument may be dropped: the unit assertion in plan row 18 compares the executed vector with the contract's declared set, and the integration evidence is plan row 16.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the argument assertion is plan row 18 and the integration evidence is plan row 16; both carry their own documents, so this row has no companion.

## Compatibility considerations
- The frozen shellmcp002 Plan owns the termination and outcome mapping for this module; plan Assumptions record that this row changes only the argument construction, so the outcome pins are unaffected.
- `scripts/mcp_servers/shell/shell_execution_plan.py` is the plan builder that consumes the sandbox arguments and is not changed.
- Existing pins: `tests/mcp_servers/shell/test_subprocess_runner.py` (plan row 18) and `tests/integration/test_shell_firejail_isolation.py` (plan row 16).

## Security considerations
- Dropping an isolation argument would make the executed process weaker than the documented contract; the test asserts the full set rather than a subset (AC-1, `REQ-010`).

## Rollback considerations
N/A: revert the commit; the module has no state and one contract dependency.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/subprocess_runner.py`, `uv run mypy scripts/mcp_servers/shell/subprocess_runner.py`, `uv run bandit -r scripts/mcp_servers/shell/subprocess_runner.py`.
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` (plan Validation plan).
- `uv run pytest tests/integration/test_shell_firejail_isolation.py -q -m integration` (plan Validation plan).

## Completion criteria
- The executed vector is the contract's argument set for the authorized CWD, with no isolation argument dropped (AC-1).
- No `shell=True` and no mechanism argument appears in the runner.

## Out of Scope
- The contract constants and `build_child_args` (plan row 4).
- Timeout, signal, and outcome mapping owned by the frozen shellmcp002 Plan.
- The integration module and its skip decision (plan rows 16, 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Reads plan row 4; cannot name a mechanism while `UNK-06` is open. Files: scripts/mcp_servers/shell/subprocess_runner.py. Decision recorded 2026-12-09: cwd is an optional keyword (empty means no working directory in scope, tolerated per plan row 4 decision); the contract is a constructor argument defaulting to build_child_args, so no call site change. Line citation retargeted to symbol-only form. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests are plan rows 18 and 16. N/A: no test change in this row; the argument assertion is plan row 18 and the integration evidence is plan row 16. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit. ; targeted run tests/mcp_servers/shell/test_subprocess_runner.py: 13 passed. Validators: ruff format/check pass, mypy pass, bandit 0, lint-imports 10 kept/0 broken, check_module_size pass. Gate detect_stale_references fails only on plan row 4 document (new_target_exists, resolved at batch close). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Evidence pointer is plan row 34. N/A: no documentation row matched this procedure scope; the executed-vector evidence pointer is plan row 34. |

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
- **Requirement ID**: REQ-001, REQ-010
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`
