## Goal
Prove each isolation element through a real Firejail run, and state a skip reason naming the missing requirement when the host cannot run it, so the contract is evidenced by execution instead of by a mocked binary lookup (REQ-004, REQ-010, REQ-011, AC-1, AC-9).

## Scope
**Release unit**: integration evidence

New integration module with one test per isolation element. A failing isolation case is reported as a finding; no argument is weakened to make a case pass (plan Tests, `REQ-010`).

## Assumptions
- The marker convention already exists: `tests/integration/` modules carry `pytestmark` with the `integration` marker, which `pyproject.toml:150` registers, and the contract-traceable convention `tests/integration/test_capacity_policy_invariant.py:57` uses `[pytest.mark.contract, pytest.mark.integration]`. This module follows that form with the `REQ-004` citation in its docstring, so `tools/check_test_taxonomy.py` reports no finding for a `contract` marker that carries a citation.
- `tests/integration` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`) and this file has no baseline entry, so no baseline entry is added and the gate inspects it only for citation and marker registration (plan Validation plan).
- The skip decision reads `real_firejail_binary` (new, plan row 14), the pre-shim lookup, because `tests/conftest.py:356-364` patches `shutil.which` to report Firejail present on hosts without it (AC-9).
- Baseline at the current revision: `uv run pytest tests/integration -q -m integration` = 53 passed, 115 deselected. The plan's recorded 42 is the count at the plan's revision; the difference is scope, not failure.
- The privilege precondition (`--noroot`, identity switching) has no settings in the repository (`UNK-02`), so the identity case skips with a stated reason rather than assuming the host can run it.
- CI has no Firejail install step (`UNK-05`), so the module is expected to skip there; the skip reason vocabulary must say that the run is operator-run when the binary is absent.
- The mechanism for host-path isolation is `UNK-06` and depends on `UNK-04`; the case asserts what the contract requires and reports the mechanism as unconfirmed, and cannot be resolved by choosing whichever mechanism passes on this host (`REQ-010`).

## Design decisions
- One test per isolation element, each naming its requirement, so a skip reports which requirement is missing rather than which argument failed (AC-9).
- Skip only for what the host cannot provide (binary, privileges, runtime Landlock support); never skip an element the host can prove, because a skipped proof is not evidence (AC-1).
- The skip reason names the requirement and the missing precondition, not a path or a version value copied from the host (AC-10).

## Alternatives considered
- Assert isolation through the mocked binary lookup: rejected, because AC-9 requires the skip decision to come from the real host binary, and a mocked lookup cannot distinguish a host that can run Firejail from one that cannot.
- Assert the read-only root through Landlock only: rejected, because `UNK-04` reports the probe host as runtime-unsupported, so an assertion that passes only on a Landlock host would weaken the contract (`REQ-010`).
- Run the whole module without the marker so it executes on every host: rejected, because collection fails on hosts without Firejail, which is why `tests/conftest.py:356-364` reports the binary present.

## Implementation
### Target file
`tests/integration/test_shell_firejail_isolation.py` (new)
### Procedure
1. Build the module with `pytestmark = [pytest.mark.contract, pytest.mark.integration]` and the `REQ-004` citation in the docstring.
2. Add one case per element: authorized CWD readable and writable, the isolated host paths not visible, external network, loopback, DNS, Unix socket, inherited file descriptors, and the final execution identity (AC-1).
3. Skip each case through `real_firejail_binary` (new, plan row 14) with a reason naming the requirement and the missing precondition (AC-9).
4. Assert the executed arguments are the contract's set from `build_child_args` (new, plan row 4), so a failing element reports the contract rather than the argument string.
5. Record `UNK-02` and `UNK-04` as privilege and support preconditions in the skip vocabulary; do not assert an enforcement mechanism the host cannot run.

### Method
New integration test module over a real Firejail run with a documented skip path; no new fixture beyond plan row 14, no CI change, no install step.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- `tests/mcp_servers/conftest.py` is read unchanged (`REQ-004`, plan Reference Files).

### Companion test files
N/A: this row is the test row for plan rows 4 and 6; the plan lists its integration assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 14 and 4: the skip decision needs the exposed lookup, and the assertions need the contract module.
- The shell health, discovery, and status modules run without the integration marker on the current host, so this module must not change their outcome (plan Tests).
- `tests/mcp_servers/shell/test_subprocess_runner.py` (plan row 18) keeps its unit assertions; the integration evidence complements them rather than replacing them.

## Security considerations
- A failed isolation case is reported, not weakened: the plan states no argument may be dropped to make a test pass (`REQ-010`), which is the control that keeps the contract fail-closed.
- Skip reasons carry requirement names and precondition names, no path or version value copied from the host (AC-10).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/integration/test_shell_firejail_isolation.py`, `uv run mypy tests/integration/test_shell_firejail_isolation.py`.
- `uv run pytest tests/integration/test_shell_firejail_isolation.py -q -m integration` (plan Validation plan), against the 53-passed, 115-deselected baseline.
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).
- Full suite: `uv run pytest -n logical -m "not repo_scan" -q`, where the module skips with a stated reason on a host without Firejail (plan Validation plan).
- `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Each element has one case that passes on a host that can run the contract, and each case that cannot run states a reason naming the missing requirement (AC-1, AC-9).
- The skip decision comes from the real host binary, not the shim (AC-9).
- No isolation argument is weakened (AC-1, `REQ-010`).

## Out of Scope
- The contract constants (plan row 4) and the exposed lookup (plan row 14).
- CI changes, which are out of this Plan's scope (`REQ-011`).
- The privilege settings and the service unit, which stay Needs-Confirmation (`UNK-02`, `UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 14 and 4; identity and read-only-root cases cannot assert a mechanism while `UNK-02`/`UNK-04` are open. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the integration test row for plan rows 4 and 6. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Integration-evidence unit: validation runs with plan rows 14 and 15. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Evidence pointer is plan row 34. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-04` Needs-Confirmation: the read-only-root case cannot assert Landlock enforcement on a host where runtime support is unconfirmed, and `UNK-06` cannot be closed without it. Needs-Confirmation. | No | — |
| 1 | `UNK-05` Needs-Confirmation: CI has no Firejail install step, so the module is expected to skip there and cannot serve as CI evidence; whether it is operator-run only needs owner confirmation. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-010, REQ-011
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/integration/test_shell_firejail_isolation.py`
