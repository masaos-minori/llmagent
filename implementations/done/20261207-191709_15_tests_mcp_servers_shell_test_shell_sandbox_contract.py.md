## Goal
Give the declared contract a test target: the contract names every required isolation element, the argument set keeps the authorized CWD visible, and the startup validation reports the state the contract defines for option support and the version policy (REQ-001, REQ-002, AC-1, AC-3).

## Scope
**Release unit**: integration evidence

New unit test module for plan row 4. It asserts contract data through `build_child_args` (new, plan row 4), so the assertions hold without a Firejail binary on the host; the real-binary evidence is plan row 16.

## Assumptions
- No module exists; the nearest existing pin is `tests/mcp_servers/shell/test_shell_security_validation.py:34`, which patches the binary lookup only, so nothing asserts the contract today (plan Repository Evidence).
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py`) and this file has no baseline entry, so the gate reports nothing for it. If a `contract` marker is added it must carry a requirement citation, which is the `REQ-001`/`REQ-002` citation named in the module docstring.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 288 passed plus 4 allowed-red mirror pins (plan row 17); the new cases add to that count. The 147 figure recorded when this row was generated is stale against the current suite.
- The version-policy case can only assert the state, not a version value, because `UNK-01` is Needs-Confirmation; the case asserts that the policy constant carries no value until the owner confirms it.
- The option-support case asserts the comparison against `REQUIRED_OPTIONS` (new, plan row 4), which is decidable from the contract constants alone.

## Design decisions
- One case per required element rather than one case per argument string, so a coverage report shows which element has no assertion (AC-1, plan Validation plan).
- The authorized-CWD case asserts visibility and writability as the contract states, so a case that would pass only by removing the CWD argument cannot exist here (AC-1).
- No case asserts a mechanism the host cannot run: the host-path isolation case asserts that the contract names the requirement, not that a particular mechanism enforces it, because `UNK-06` depends on `UNK-04`.
- Decision recorded 2026-12-10: the CWD-visibility case asserts it through the two argument groups being disjoint, since the contract states the read-only root through `CONTRACT_ARGS` and the working-directory rule through `CWD_ARGS`; the returned vector is then compared group by group so no isolation argument can be dropped.
- Decision recorded 2026-12-10: the version-policy case asserts the constant carries no value, then asserts the comparison's state by supplying numeric segments through the case with the policy name patched, so the assertion names the state code only and no version text appears in it (AC-10). The value stays unconfirmed; the case does not state a policy.

## Alternatives considered
- Assert the executed prefix through `SubprocessRunner`: rejected, because plan row 18 covers the runner, and asserting the same literal in two places keeps a literal as the source of truth.
- Assert the version policy against the host binary: rejected, because `UNK-01` has no confirmed value and the probe host's version must not enter the design or the assertions (AC-10).

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_sandbox_contract.py` (new)
### Procedure
1. Assert `REQUIRED_ISOLATION_ELEMENTS` (new, plan row 4) names each element the plan requires: read-only root with the authorized CWD writable, external network, loopback, DNS, Unix socket, inherited file descriptors, and the final execution identity.
2. Assert `build_child_args` (new, plan row 4) returns the contract's argument set for a given authorized CWD, and that no argument removes CWD visibility or writability (AC-1).
3. Assert the startup option-support case: a backend that does not provide a required option yields `sandbox_option_unsupported` (plan row 1) as a posture result, not as a runtime degradation (AC-3).
4. Assert the version-policy case reports `sandbox_version_below_policy` (plan row 1) when the observed version is below the declared policy, with no literal version value in the assertion.
5. Assert `ISOLATED_HOST_PATHS` (new, plan row 4) is non-empty and carries no deployed absolute path value (AC-10).
6. Name `REQ-001` and `REQ-002` in each case so the requirement-to-test mapping is readable from the file.

### Method
New unit test module over the contract constants and one pure function; no fixture, no marker required, no host binary.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 4; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 4 and 5 landing in plan order; the option-support and version-policy cases cannot assert a state the emitter does not produce yet.
- `tests/mcp_servers/shell/test_shell_security_validation.py` (plan row 17) keeps its existing present/absent pins unchanged.
- The shell health, discovery, and status modules run without the integration marker on the current host; this module adds no marker and must not change their outcome (plan Tests).

## Security considerations
- The assertions are data-only, so no host path, version value, or credential appears in the test file (AC-10).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_sandbox_contract.py`, `uv run mypy tests/mcp_servers/shell/test_shell_sandbox_contract.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run pytest --cov` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, which reads `scripts/mcp_servers/shell/shell_sandbox_contract.py` directly.
- `uv run python tools/check_test_taxonomy.py` (no findings); `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every required element has a case, the argument set keeps the authorized CWD visible, and the option-support and version-policy states are reported as posture failures (AC-1, AC-3).

## Out of Scope
- The contract constants themselves (plan row 4) and the startup emitter (plan row 5).
- The executed-argument assertion, which is plan row 18.
- The real-binary isolation evidence and its skip decision, which are plan rows 16 and 14.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | New test file; depends on plan rows 4 and 5. Files: tests/mcp_servers/shell/test_shell_sandbox_contract.py (new). 13 cases: one per required element against the plan's list, the disjointness of the two argument groups, the group-by-group comparison of build_child_args, the option-support posture failure, the version-policy no-value case plus the comparison state, and the host-path name set. Line citation retargeted and the two shape decisions recorded in Design decisions. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 4. This row is the test row for plan row 4; the 13 cases are the change itself. Data-only, no marker, no fixture, no host binary. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Integration-evidence unit: validation runs with plan rows 14 and 16.  with coverage and diff-cover. Targeted run: 13 passed. Shell directory: 288 passed + 4 allowed-red mirror pins (plan row 17), so no existing outcome moved; the baseline this row recorded (147 passed) is stale against the current revision. Validators: ruff format/check pass, mypy pass, check_test_taxonomy no findings, run_validation_gates pass; run_procedure_cycle_checks reports only new_target_exists for this row's own created target, which resolves at batch close when the (new) marker is removed. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Evidence pointer is plan row 34. N/A: no documentation row matched this procedure's scope; the evidence pointer is plan row 34, which carries its own procedure document. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-01` Needs-Confirmation: the version-policy case cannot assert a policy value, so the case asserts only that no value is declared until the owner confirms the policy. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/mcp_servers/shell/test_shell_sandbox_contract.py`
