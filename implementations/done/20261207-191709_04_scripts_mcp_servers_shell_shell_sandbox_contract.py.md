## Goal
Make the Firejail argument set a declared, code-owned contract, so the applied arguments can be validated against a stated requirement instead of against a hardcoded prefix (REQ-001, REQ-002, REQ-010, AC-1, AC-3, AC-9).

## Scope
**Release unit**: readiness derivation

New pure module inside the shell package: the required isolation elements, the arguments that implement them for the authorized CWD, the host paths that must be isolated, the required option and compile-time-support set, and the version policy. It reads no configuration, no `setrlimit` value, and no host binary; the service passes the values in, as shellmcp004 established for the execution plan (plan Design).

## Assumptions
- Import direction: this module imports only `scripts/shared/security/result_dto.py` and the shell package's own modules, so `uv run lint-imports` stays at 10 kept contracts and the new module does not import `agent` (`REQ-014`, plan Design).
- The version policy value is `UNK-01` Needs-Confirmation: no version is defined in the repository, so the module declares the policy as a named constant with no value, and the probe host's Firejail 0.9.76 is not copied into it or into any design document (AC-10).
- The host-path isolation mechanism is `UNK-06`: `--exclude=<path>` is rejected as an invalid option on the probe host, so the contract names the requirement, not the mechanism. The choice between profile-based blacklist, `--bind`, and Landlock depends on `UNK-04` and is not decided by which mechanism makes a test pass (`REQ-010`).
- The authorized CWD stays visible and writable inside the sandbox (`REQ-001`), so the contract cannot add an argument that removes it.
- Names this module declares: `REQUIRED_ISOLATION_ELEMENTS` (new), `CONTRACT_ARGS` (new), `ISOLATED_HOST_PATHS` (new), `REQUIRED_OPTIONS` (new), `COMPILE_TIME_SUPPORT` (new), `MIN_SUPPORTED_VERSION` (new), `build_child_args` (new).

## Design decisions
- Contract, not configuration: the elements and arguments are constants in code, so a startup validation can compare the installed backend against them without reading configuration (plan Design).
- Requirement over mechanism: the module states that the host paths must be isolated and that the read-only root must be enforced; it does not encode `--exclude` or assert Landlock enforcement on a host that cannot run it (`UNK-04`, `UNK-06`).
- The module decides nothing about policy: the CWD, identity, environment, and allowlist decisions stay with the frozen shellmcp001 Plan (REQ-015), and the plan shape stays with shellmcp004 (REQ-015).

## Alternatives considered
- Validate the prefix string in `scripts/mcp_servers/shell/subprocess_runner.py`: rejected, because the plan names this module as the contract and the runner as its consumer (rows 6, 18); a string comparison in the runner would keep the contract unreadable.
- Encode `--exclude` for each isolated host path: rejected, because the option is rejected on the probe host and the mechanism is an open question; encoding a rejected option would make the contract unimplementable and the test pass only by weakening it (`REQ-010`).
- State the minimum version as the probe host's version: rejected, because `UNK-01` is unconfirmed and AC-10 forbids copying a deployed version into the design.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_sandbox_contract.py` (new)
### Procedure
1. Declare `REQUIRED_ISOLATION_ELEMENTS` (new): the elements the contract requires — read-only root with the authorized CWD writable, external network, loopback, DNS, Unix socket, inherited file descriptors, and the final execution identity.
2. Declare `CONTRACT_ARGS` (new) as the argument set that implements the elements, keeping the existing `--private --net=none --noroot` behavior and adding nothing that removes the authorized CWD.
3. Declare `ISOLATED_HOST_PATHS` (new): the host paths that must not be visible inside the sandbox, as names the contract owns, without a deployed absolute path value.
4. Declare `REQUIRED_OPTIONS` (new) and `COMPILE_TIME_SUPPORT` (new) as the option and support set startup validates; the version policy is `MIN_SUPPORTED_VERSION` (new), declared with no value while `UNK-01` is unconfirmed.
5. Define `build_child_args` (new) taking the authorized CWD and returning the argument list the runner executes, so the contract is the only source of the prefix (plan row 6).

### Method
One new module: constants and one pure function. No configuration read, no process creation, no `setrlimit`, no audit append, no dedup acquisition, no host-binary lookup.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The new module is not in `pyproject.toml`'s coverage omit list, so diff coverage reads it directly; the assertions live in `tests/mcp_servers/shell/test_shell_sandbox_contract.py` (plan row 15, AC-11). Only `scripts/mcp_servers/shell/shell_server.py` is omitted.
- `REQUIRED_OPTIONS` (new) is the set startup compares against the installed backend; the comparison itself is plan row 5, not this row.

### Companion test files
N/A: the contract test is plan row 15 and carries its own document; this row writes no test.

## Compatibility considerations
- Consumer: `scripts/mcp_servers/shell/subprocess_runner.py` (plan row 6) builds the child arguments from `build_child_args` (new). `scripts/mcp_servers/shell/shell_execution_plan.py` is the plan builder that consumes the sandbox arguments and is not changed (plan Reference Files, REQ-015).
- `scripts/mcp_servers/shell/shell_models.py` carries the typed denial code defined by shellmcp001 and is read, not changed.
- Existing tests that assert the prefix as a literal must be updated by plan row 18 in the same unit; no isolation argument may be dropped to keep them passing (`REQ-010`).

## Security considerations
- The contract is a fail-closed statement of what must be isolated; no test may weaken it to pass (`REQ-010`, plan Risk).
- The module holds no deployed path or version value, so no operational detail travels through a design module or a report (AC-10).

## Rollback considerations
N/A: revert the commit; the module has one consumer (plan row 6) and no state.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_sandbox_contract.py`, `uv run mypy scripts/mcp_servers/shell/shell_sandbox_contract.py`, `uv run bandit -r scripts/mcp_servers/shell/shell_sandbox_contract.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py -q` (plan Validation plan).
- `uv run lint-imports` (10 kept, 0 broken), `uv run python tools/check_module_size.py`.

## Completion criteria
- The contract names every required element and the argument set keeps the authorized CWD visible (AC-1).
- `build_child_args` (new) is the only source of the prefix, and no isolation argument is dropped (AC-1).
- The version policy carries no value while `UNK-01` is unconfirmed, and the mechanism stays recorded as `UNK-06`.

## Out of Scope
- The startup validation itself (plan row 5) and the argument construction in the runner (plan row 6).
- The CWD, identity, environment, and allowlist policy owned by the frozen shellmcp001 Plan.
- CI changes, the service unit (`UNK-03`), and the Linux capability settings (`UNK-02`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Argument set cannot name the isolation mechanism until `UNK-04`/`UNK-06` are confirmed. Files: scripts/mcp_servers/shell/shell_sandbox_contract.py (new). Blocker stays open for the mechanism choice; per the design the contract names the requirement only, so no mechanism argument is carried and the step is implementable as written. build_child_args refuses an empty cwd (the contract requires an authorized working directory). Decision recorded 2026-12-09: build_child_args also carries SANDBOX_BINARY so the contract is the only source of the full executed prefix (plan row 4 evidence starts with the binary), and it tolerates an empty cwd, which is the state plan row 6 consumes while UNK-06 is open; the earlier empty-cwd refusal is withdrawn per the plan row 6 decision. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests are plan row 15; this row writes no test. N/A: no test change; the contract test is plan row 15. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; the new module is measured through plan row 15. ; the new module is measured through plan row 15, which also provides the coverage. Validators: ruff format/check pass, mypy pass, bandit 0 findings, lint-imports 10 kept/0 broken, check_module_size pass, run_validation_gates pass (check_docstrings passes with the em-dash module-docstring format). Known batch state: detect_stale_references reports new_target_exists on this document because its own target file was created during this cycle while the document stays open pending the end-of-batch close; archived procedures are not checked, so this resolves at batch close. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Contract statement is plan row 29. N/A: no documentation row matched this procedure's scope; the contract statement is plan row 29. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-06` cannot be closed without `UNK-04`: the contract names the host-path isolation requirement, but the mechanism (profile blacklist, `--bind`, or Landlock) needs owner confirmation, so `CONTRACT_ARGS` (new) cannot carry a mechanism argument yet. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002, REQ-004, REQ-010, REQ-014
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/mcp_servers/shell/shell_sandbox_contract.py`
