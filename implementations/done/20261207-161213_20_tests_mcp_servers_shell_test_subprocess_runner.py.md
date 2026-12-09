## Goal
Replace the pins that preserve the removed kill path and the swallowed final wait, and add the cases for bounded partial output, the recorded kill steps, signal exit, unconfirmed termination, spawn failure, and resource-limit termination (REQ-001, REQ-002, REQ-003, REQ-013, REQ-015).

## Scope
**Release unit**: Outcome vocabulary and mapping
One existing test file, reached through row 6's runner. The service-level coverage stays in `tests/mcp_servers/shell/test_shell_mcp_service.py` (`TestKillPolicy`).

## Assumptions
- The module pins two behaviors this Plan removes: `TestKillTimedOutProcessPublic` (`tests/mcp_servers/shell/test_subprocess_runner.py:48-63`, both cases call `runner.kill_timed_out_process` at `:55` and `:62`) and `test_final_safety_wait_timeout_is_swallowed` (`:105-110`), which asserts that a final `wait` timeout is swallowed. Those pins are replaced, not extended (REQ-013, AC-11).
- The module docstring's locked-behavior list (`tests/mcp_servers/shell/test_subprocess_runner.py:7-14`, the public-kill entry at `:8-9`) names the public unconditional kill and the swallowed safety-net wait; both lines are removed with the replaced pins, so the docstring does not describe behavior the module no longer asserts.
- The module has no `pytestmark` and `tests/mcp_servers` outside `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` (`tools/check_test_taxonomy.py:66-70`: `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so the gate requires no marker. The retained pins stay characterization; the new cases carry `@pytest.mark.contract` with the requirement citation, so CI reports them as blocking contract assertions (`rules/toolchain.md` section 6).
- The runner's return shape changes to the typed process record (row 5), so every case here reads the record's termination kind and exit evidence rather than the four-value tuple (`scripts/mcp_servers/shell/subprocess_runner.py:61-98`, the return at `:97`).
- `truncate_output` (`scripts/mcp_servers/shell/subprocess_runner.py:126-134`) is the bound the partial-output case asserts, so the asserted size is the configured cap, not an arbitrary length.

## Design decisions
- Replace rather than keep the two removed-behavior pins: keeping them would pin a public kill path the plan removes and a swallowed timeout the plan redefines.
- Assert the recorded kill steps as data on the record (graceful signal, forced kill, final wait), so the assertion reads what the mapping reads, not the mock call log.
- The unconfirmed-termination case asserts the termination kind, not an exit code, because the parent has no exit evidence in that case (REQ-001).
- The resource-limit case asserts the signal the runner observed (the CPU-time and file-size signals); the attribution to `resource_limit_exceeded` is decided by the mapping, so this file asserts the evidence and Plan row 19 asserts the code (UNK-01).

## Alternatives considered
- Keep `TestKillTimedOutProcessPublic` as a test of the policy-aware path: rejected, because the case asserts an unconditional SIGKILL, which is the behavior REQ-013 removes.

## Implementation
### Target file
`tests/mcp_servers/shell/test_subprocess_runner.py`
### Procedure
1. Remove `TestKillTimedOutProcessPublic` (`tests/mcp_servers/shell/test_subprocess_runner.py:48-63`) and the two docstring lines that describe it (`:8-9`).
2. Replace `test_final_safety_wait_timeout_is_swallowed` (`:105-110`) with the unconfirmed-termination case: a killed process that is never reaped reports the unconfirmed termination kind (REQ-001).
3. Add the bounded partial-output case: on the timeout path the record carries the bytes the pipes delivered, bounded by `truncate_output` (REQ-002).
4. Add the per-step kill-record case: the graceful signal, the forced kill, and the final wait appear as recorded steps (REQ-001).
5. Add the signal-exit case and the resource-limit signal case (the CPU-time and file-size signals) (REQ-001, AC-2).
6. Add the spawn-failure case, with the termination kind recorded before any exit evidence exists (REQ-001, AC-1).
7. Add the resource-cleanup case: the read task is cancelled, the readers are released (the pipe transports close when the process is reaped), and the process group is accounted for on the timeout and spawn-failure paths (REQ-003, AC-7). The test asserts the record's kill steps and that no task or reader survives the call; the pipe transport has no public close, so it is not asserted as a direct call (Step 3b 2026-12-08).
8. Update the module docstring's locked-behavior list to the behaviors the file asserts after the change.

### Method
Test-only change in one file; existing `_make_runner()` and `_make_proc()` helpers, no new fixture. The new cases assert the typed record's fields.

### Details
- If a `patch()` is added for the signal or the resource limit, `tools/check_mock_patch_targets.py` must pass for it.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- `tests/mcp_servers/shell` must keep passing at its current baseline of 197 tests (the plan's recorded 147 is stale); the pins replaced here are the public-kill pins and the swallowed-wait pin only.
- The service-level kill coverage in `tests/mcp_servers/shell/test_shell_mcp_service.py` (`TestKillPolicy`) stays valid, because the policy-aware path is the one it exercises.
- The return-shape change is read by `scripts/mcp_servers/shell/shell_service.py` (row 7) in the same release unit, so the file cannot pass before both land.

## Security considerations
- The resource-cleanup case is the assertion that no process, pipe, or task survives a call, which is the bounded-execution guarantee AC-7 states.

## Rollback considerations
N/A: revert the commit together with row 6, which defines the behaviors these tests assert.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the current baseline of 197 passed (the plan's recorded 147 is stale).
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No test asserts the removed public kill method or a swallowed final wait, and each termination step, the bounded partial output, the unconfirmed exit, the signal exit, the spawn failure, and the resource cleanup have a case (REQ-001, REQ-002, REQ-003, REQ-013, REQ-015, AC-1, AC-2, AC-3, AC-7, AC-8, AC-11, AC-12).

## Out of Scope
- The mapping from a process record to an outcome and a code (Plan row 19).
- The service's audit record and handler shape (Plan row 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-213000 | 20261208-220000 | Executed in the amended order. TestKillTimedOutProcessPublic and the two docstring lines that describe it are removed; test_final_safety_wait_timeout_is_swallowed is replaced by the case that asserts a final wait timeout is reported, so the record carries the unconfirmed kind. The retained private pins now pass the steps list and assert the recorded steps as data. Added: the bounded partial-output cases (the cap half on both the EOF path and the timeout path with the truncated flag), the per-step kill-record cases, the signal-exit case, the resource-limit case, the spawn-failure case, the reader-release case, and the real-subprocess resource-cleanup case. The module docstring lists the behaviors the file asserts after the change; the new cases carry pytest.mark.contract with the requirement citation and the real-subprocess cases carry pytest.mark.integration. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the Validation plan is the run of the file, recorded in step 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-220000 | 20261208-221500 | The file passes 13 tests, and three consecutive runs returned the same result, so the real-subprocess cases are not flaky. ruff format --check, ruff check, mypy on the file, check_docstrings, check_test_taxonomy, check_mock_patch_targets, and run_validation_gates pass; the only gate finding is new_target_exists on this document, which is the expected post-execution state. The resource-limit case is reached through RLIMIT_FSIZE, which the runner does apply, by patching _MAX_WRITTEN_FILE_MB to 1 MB for one call so the delivered SIGXFSZ is observable; the write stops at the limit, which the case asserts. Attribution to the code is not asserted here, per the Design decision. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 29 of the Plan, which has its own procedure document. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-013, REQ-015
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`
