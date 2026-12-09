## Goal
Assert stage-by-stage parity between the preview plan and the applied plan for allowed requests, and denial parity for refused requests, so a request that obtains a preview cannot be denied later (REQ-001, REQ-002, REQ-003, REQ-004, REQ-013, REQ-014).

## Scope
**Release unit**: preview parity

One new test file for the plan builder. It compares two consumers of the same record; it does not assert the execution result, which the existing service tests cover.

## Assumptions
- The plan builder is called with an injected `ShellPolicy` and an injected base environment, so the parity tests compare the two consumers without configuration IO (plan Test seams); `_make_service` (`tests/mcp_servers/shell/test_shell_mcp_service.py:116-133`) and `_make_policy` (`:87-115`) are the existing fixtures for the injected boundary. Corrected citations, 2026-12-09.
- The applied-path record is captured through the patched subprocess-creation boundary, following the existing no-subprocess case (`tests/mcp_servers/shell/test_shell_mcp_service.py:814-821`), so no real process is created. Correction 2026-12-09: `ShellService()` construction resolves the sandbox backend through `init_sandbox()`, which refuses `none` and needs the `firejail` binary, so the file carries the autouse `_firejail_present` fixture that `tests/mcp_servers/shell/test_shell_command_arg_contract.py:29-38` uses; the claim that no test depends on the `which` shim does not hold. The sandbox case asserts the resolved backend value, not the gate.
- **Step 3a correction (2026-12-09)**: this file does not exist yet, so it is still a new-file creation. Partial parity is already asserted by `TestSingleNormalizedPlan` (`tests/mcp_servers/shell/test_shell_mcp_service.py:683-758`), which compares one plan object with the preview text; the field-for-field record parity between the two consumers and the per-stage denial cases are what this file adds.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so a marker is only checked for citation; this file carries `pytestmark = pytest.mark.contract` with the source issue named in the module docstring, as `tests/mcp_servers/shell/test_shell_mcp_service.py:56` does. Corrected citation, 2026-12-09.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed; new cases add to that count (plan Tests). Re-baselined 2026-12-09: 262 passed.
- The outcome and code compared in the denial cases are the vocabulary the frozen shellmcp002 Plan defines (`plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` rows 2, 3); this row adds no code.
- The stages asserted are the plan builder's own order: normalization, argument contract, executable resolution, CWD validation, environment key policy, limit clamping, sandbox backend, identity (REQ-003).

## Design decisions
- One case per stage for an allowed request, each naming the requirement ID in its docstring, so a coverage report shows which stage is untested (plan Tests, AC-11).
- The parity assertion compares the record fields, not the rendered text, so the display formatting cannot satisfy it (REQ-002).
- A stage denial is asserted by constructing a request that fails at that stage alone, so the first refused stage is unambiguous and the denial record carries no plan fields (AC-2).
- The sandbox backend case asserts the resolved value the builder reports; the rule that chooses between `firejail` and `none` belongs to the shellmcp005 Plan, so no case here depends on the host having the binary.

## Alternatives considered
- Assert parity by comparing the preview text with the applied call arguments: rejected, because the text is a rendering and the plan says the record is the interface; a formatting change would pass while the record diverged.
- Put the parity cases in `tests/mcp_servers/shell/test_shell_mcp_service.py`: rejected, because the plan names a new parity file for the plan builder as coverage source (AC-11), and the service file's existing sections are the pins this row does not touch.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_preview_plan_parity.py` (new at plan time; created 2026-12-09 by this procedure, so its citations are checkable)
### Procedure
1. Build the module around the injected policy and base environment, using the existing `_make_policy` (`tests/mcp_servers/shell/test_shell_mcp_service.py:87-115`) and `_make_service` (`:116-133`) fixtures. Corrected citations, 2026-12-09.
2. Add one allowed-request case per stage — normalization, argument contract, executable resolution, CWD validation, environment key policy, limit clamping, sandbox backend, identity — and assert the preview record equals the applied record field by field (REQ-001, REQ-002, REQ-003, AC-1).
3. Capture the applied record through the patched subprocess-creation boundary at `scripts/mcp_servers/shell/subprocess_runner.py:78`, so the comparison is between the same call and its consumer (AC-1). Corrected citation, 2026-12-09.
4. Add the denial-parity cases: for each stage denial, assert the same typed outcome and the same registry code on both paths and that no plan record exists (REQ-004, AC-2). The builder side is asserted as a `PlanDenial` record, and the service side is asserted as the `ShellAuthorizationError` the service raises from that record (row 5 Design decisions, user decision 2026-12-09), so both readings carry the same stage, code, and outcome.
5. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
One new contract test module over the plan builder and its two consumers; no new fixture, no store or configuration access, no real subprocess.

### Details
- The environment field is compared as key names only, so a case that would compare values fails by design and the file cannot carry a credential (REQ-009, AC-6).
- The file asserts the effective limits as values, not as enforceability; the parent observes only the exit result, so no case here can prove enforcement (UNK-01).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 1, and its path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py` must keep passing unchanged (AC-10); this file tests the same decision through the plan builder, not the pins that file locks.
- The file depends on plan rows 1 and 2 landing in plan order, because the record and the two names it reads are created there.
- It is part of the preview-parity unit, so it cannot be validated before the service consumes the plan (plan Release units).

## Security considerations
- The denial-parity cases are the control that keeps a preview from approving a request the policy refuses at the ADMIN tier (plan Reason for Change).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_preview_plan_parity.py`, `uv run mypy tests/mcp_servers/shell/test_shell_preview_plan_parity.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_preview_plan_parity.py tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, re-baselined 2026-12-09 to 262 passed (plan Validation plan).
- `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, which reads the plan-builder module through this file (AC-11).
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Each stage of an allowed request produces one asserted field-for-field parity, and each stage denial produces the same outcome and code on both paths with no plan record (AC-1, AC-2).
- The plan-builder module reaches the 90% coverage threshold through this file and the no-side-effect file.

## Out of Scope
- The no-side-effect assertions, which plan row 7 writes.
- The key-name display assertions with a secret-shaped value, which plan row 9 writes.
- The wire-boundary payload assertions, which plan row 10 writes.
- The sandbox gate rule that chooses the backend, which the shellmcp005 Plan owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-181339 | 20261209-181339 | New test file; depends on plan rows 1 and 2. Files: tests/mcp_servers/shell/test_shell_preview_plan_parity.py (new, 12 cases). Stage-parity cases read the record fields; the applied record is captured at the subprocess-creation boundary and the limit/identity applier, so no real process is created. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-181339 | 20261209-181339 | This row is the test row. 12 passed; tests/mcp_servers/shell 274 passed against the 262 baseline. Denial parity asserts the record stage, the registry code, and the reported exception agree, so the case compares the same decision rather than object identity. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-181339 | 20261209-195000 | Coverage source for the plan-builder module, AC-11. ruff check/format, check_mock_patch_targets, check_test_taxonomy, check_docstrings, run_validation_gates pass; mypy reports only the pre-existing tests/conftest.py:364 finding. Coverage and full-suite runs pending at end of batch. Correction 2026-12-09: the autouse fixture that reports the firejail binary present is needed for ShellService construction, following test_shell_command_arg_contract.py:29-38, so the procedure's claim that no case depends on the which shim does not hold; the sandbox case asserts the resolved backend value. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004, REQ-013, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/mcp_servers/shell/test_shell_preview_plan_parity.py`
