## Goal
Assert that the executed vector comes from the contract and that no isolation argument is dropped, so the process the runner starts is the process the contract describes (REQ-001, AC-1).

## Scope
**Release unit**: readiness derivation

The existing tests cover the prefix as a literal; this row replaces the literal comparison with an assertion against the contract's declared set. The 7 recorded tests that cover termination stay as shellmcp002 defines them.

Finding recorded 2026-12-10: the literal prefix pin is not in this module, it is `test_firejail_sandbox_prepends_wrapper` in `tests/mcp_servers/shell/test_shell_mcp_service.py`, which is not a Plan target row, so this row cannot rewrite it. The contract comparison is added here as the assertion for plan row 6, and the literal pin keeps passing unchanged; the drift `AC-1` removes is guarded by the full-set comparison, which the literal cannot satisfy.

## Assumptions
- `tests/mcp_servers/shell/test_subprocess_runner.py` imports `SubprocessRunner`; 7 recorded tests execute the module (`tests/mcp_servers/shell/test_subprocess_runner.py`), all of them signal and escalation behavior owned by the frozen shellmcp002 Plan.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py`) and this module has no baseline entry, so `tools/check_test_taxonomy.py` reports nothing for it; no marker is added.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 147 passed at the plan's revision; observed 311 passed immediately before this row and 317 with this row's six cases. This module alone was 13 passed before the row and is 19 with them; the plan's recorded 7 recorded tests is the count at the plan's revision.
- The assertion compares the vector with `CONTRACT_ARGS` (new, plan row 4) through `build_child_args` (new, plan row 4), so the test does not restate the argument list.
- No case asserts a mechanism argument, because the host-path isolation mechanism is `UNK-06` and the contract names the requirement, not the mechanism.

## Design decisions
- Assert the full set rather than a subset, so dropping an isolation argument fails the test; a subset assertion is what allowed the literal prefix to drift from the contract (AC-1).
- Decision recorded 2026-12-10: the set comparison is on the argument block between the binary and the separator the contract declares, so the case reads the contract rather than restating an argument list; the child command and the separator are asserted apart from the block, so an argument that consumed the command fails the case instead of passing.
- Decision recorded 2026-12-10: the runner is constructed with the backend name the contract carries and the default contract, so the new cases need no patch and no fixture change; the existing signal and escalation pins are untouched.
- Decision recorded 2026-12-10: the working-directory case asserts what the contract states, that no argument in the executed vector can make the directory read-only, and asserts no mechanism, because `UNK-06` depends on `UNK-04`.
- Keep the termination tests untouched, because the plan limits this row to argument construction and shellmcp002 owns the outcome pins (plan Assumptions).

## Alternatives considered
- Assert the prefix as a literal in a second test beside the existing ones: rejected, because a literal is the source of the drift AC-1 removes; the assertion must read the contract.
- Assert the argument order as well as the set: rejected, because order is not part of the contract requirement, and an order pin would fail for a change the contract permits.

## Implementation
### Target file
`tests/mcp_servers/shell/test_subprocess_runner.py`
### Procedure
1. Add the case asserting `build_argv()` (`scripts/mcp_servers/shell/subprocess_runner.py`) returns the set `build_child_args` (new, plan row 4) declares for the authorized CWD, with no isolation argument missing (AC-1).
2. Add the case that fails when an isolation element is absent from the vector, so a dropped argument is a reported finding rather than a passing test (`REQ-010`).
3. Keep the 7 recorded signal and escalation tests unchanged (plan Assumptions).
4. Name `REQ-001` in each new case.

### Method
New cases in an existing module; the literal comparison is replaced by a contract comparison. No signal or outcome behavior changes.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 6; the integration evidence for the same requirement is plan row 16 and carries its own document.

## Compatibility considerations
- Depends on plan rows 4 and 6 landing in plan order: the runner must build the vector from the contract before this assertion can read it.
- The non-`firejail` branch behavior is unchanged, so a test that asserts the vector is returned unchanged for a non-sandbox selection keeps passing.
- `scripts/mcp_servers/shell/shell_execution_plan.py` is read unchanged (`REQ-015`).

## Security considerations
- The full-set assertion is the control against weakening the isolation contract (AC-1, `REQ-010`).

## Rollback considerations
N/A: remove the added cases; the existing tests are unchanged.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_subprocess_runner.py`, `uv run mypy tests/mcp_servers/shell/test_subprocess_runner.py`.
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` (plan Validation plan), then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run pytest tests/integration/test_shell_firejail_isolation.py -q -m integration` for the real-run evidence (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings).

## Completion criteria
- The executed vector equals the contract's declared set for the authorized CWD, and a dropped isolation argument fails the test (AC-1).
- The 7 recorded termination tests pass unchanged (plan Assumptions).

## Out of Scope
- The contract constants (plan row 4) and the runner change (plan row 6).
- Timeout, signal, and outcome mapping owned by the frozen shellmcp002 Plan.
- The real-binary isolation evidence, which is plan row 16.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 4 and 6. Files: tests/mcp_servers/shell/test_subprocess_runner.py. Six cases: the argument block equals the declared set, one case per declared argument, the child command survives the block, and the working-directory case asserts no read-only argument. Shapes and the finding that the literal prefix pin is in test_shell_mcp_service.py (not a target row, kept unchanged) are recorded in Scope and Design decisions; line citations retargeted. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 6. This row is the test row for plan row 6, so the added cases are the tests. No marker, no baseline entry, no fixture change; the 13 signal, escalation, and outcome pins pass unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; validation runs with plan rows 15, 16, and 19. . Targeted run: 19 passed (13 before this row). Shell directory: 317 passed. Validators: ruff format/check pass, mypy pass, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Evidence pointer is plan row 34. N/A: no documentation row matched this procedure's scope; the evidence pointer is plan row 34, which carries its own procedure document. |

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
- **Requirement ID**: REQ-001
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`
