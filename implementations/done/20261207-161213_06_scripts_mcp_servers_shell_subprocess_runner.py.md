## Goal
Make the runner the place that records how a process ended: keep the partial output on the timeout path, record each kill step, distinguish an unconfirmed exit from a confirmed one, release resources on every path, and remove the duplicated unconditional kill path (REQ-001, REQ-002, REQ-003, REQ-013).

## Scope
**Release unit**: Outcome vocabulary and mapping
One runner module. It produces the typed process record defined by row 5; it does not decide the outcome or the code, which is row 4's mapping.

## Assumptions
- The timeout path discards output today: `run_subprocess` (`scripts/mcp_servers/shell/subprocess_runner.py:61-98`) returns `b"", b"", True` at `:97`, so the bytes `communicate()` had already delivered at `:92` are lost when `asyncio.wait_for` at `:91` cancels the task.
- The final `wait` timeout is caught and ignored at `scripts/mcp_servers/shell/subprocess_runner.py:121-124`.
- `_kill_timed_out_process` is `scripts/mcp_servers/shell/subprocess_runner.py:100-124`, so an exit that cannot be confirmed is reported as a normal completion; this is the evidence REQ-001 separates as its own termination kind.
- Two kill paths coexist: the policy-aware `_kill_timed_out_process` (`scripts/mcp_servers/shell/subprocess_runner.py:100-124`) and the unconditional public `kill_timed_out_process` (`scripts/mcp_servers/shell/subprocess_runner.py:49-59`).
- The public method has no production caller besides the service wrapper (`scripts/mcp_servers/shell/shell_service.py:482-484`), which row 7 removes (REQ-013).
- Output stays bounded by the configured limit through `truncate_output` (`scripts/mcp_servers/shell/subprocess_runner.py:126-134`).
- Attribution of a resource-limit death from the parent is limited to the CPU-time and file-size signals (UNK-01, resolved by the owner on 2026-12-08); the runner records the signal it observed, and the mapping decides the code.
- `tests/mcp_servers/shell/test_subprocess_runner.py` is the test row for this row and carries its own design decisions (the replaced public-kill pins and the resource-cleanup case), so it is covered by its own document (Plan row 20) rather than as a companion here.

## Design decisions
- The runner returns the typed process record instead of the four-value tuple, because the record is what carries the termination kind, the kill steps, and the exit evidence together (REQ-004).
- Partial output is read from the pipes that were already delivered before the wait timed out, so the record holds the bytes the process actually wrote; the bound is the same `truncate_output` rule, so the record cannot exceed the configured cap (REQ-002).
- Kill steps are recorded as data (graceful signal, forced kill, final wait) rather than logged, so the mapping can read the evidence without parsing a log line.
- An unconfirmed exit is a termination kind, not a fallback value: a process that is killed and never reaped is reported as `termination_unconfirmed`, which is a no-auto-retry member (REQ-007).
- The single kill path is the policy-aware one; removing the public unconditional method closes the case where a caller could kill without honoring `kill_policy` (REQ-013).
- Resource release is on every path, including the timeout and spawn-failure paths: the read task is cancelled, the readers are released, and the process group is accounted for (REQ-003).
- The read is an incremental accumulator, not `proc.communicate()`, because `communicate()` cannot expose the bytes it already consumed when its task is cancelled; the buffers are the record's source, so partial output survives the timeout path (REQ-002, Step 3b 2026-12-08).
- `run_subprocess` takes the output cap as an argument, because the cap is the caller's effective value (`min(req.max_output_kb, self._max_output_kb)` at `scripts/mcp_servers/shell/shell_service.py:551`), and the record now carries the truncation flag the bound produced (`truncated`, added to the row 5 record by the owner decision on 2026-12-08), so the service reads the flag instead of recomputing it from a bounded pair (Step 3b 2026-12-08).

## Alternatives considered
- Keep the public kill method as a thin alias to the policy-aware path: rejected, because REQ-013 asks for one policy-aware path, and an alias keeps an unconditional kill reachable from the service.
- Report a lost final wait as a signal-exit kind with a non-zero code: rejected, because the parent has no exit evidence in that case, and the plan separates evidence from inference.

## Implementation
### Target file
`scripts/mcp_servers/shell/subprocess_runner.py`
### Procedure
1. Change `run_subprocess` to return the typed process record from row 5, filled with the observed termination kind, the exit evidence, the recorded kill steps, and the bounded partial output (`scripts/mcp_servers/shell/subprocess_runner.py:61-98`).
2. On the timeout path, keep the output the pipes already delivered and bound it with `truncate_output` (`scripts/mcp_servers/shell/subprocess_runner.py:126-134`) instead of returning empty bytes (REQ-002).
3. Record each kill step performed in `_kill_timed_out_process` (`scripts/mcp_servers/shell/subprocess_runner.py:100-124`) — graceful signal, forced kill, final wait — as data on the record.
4. Report a final `wait` that times out as the unconfirmed termination kind rather than swallowing the timeout at `scripts/mcp_servers/shell/subprocess_runner.py:121-124` (REQ-001).
5. Cancel the read task on the timeout path, release the readers, and account for the process group on the spawn-failure path (REQ-003). There is no public close on `asyncio.StreamReader`, so the readers are marked at EOF and the pipe transports close when the process is reaped by the final wait (Step 3b 2026-12-08).
6. Remove the public `kill_timed_out_process` method (`scripts/mcp_servers/shell/subprocess_runner.py:49-59`) and keep the policy-aware path as the only kill path (REQ-013).

### Method
Return-shape change and path consolidation inside one module; no logging, no outcome decision.

### Details
- The blast radius of removing the public method is two call sites: the service wrapper (`scripts/mcp_servers/shell/shell_service.py:482-484`) in row 7, and the public-kill pins in tests/mcp_servers/shell/test_subprocess_runner.py, both in the same release unit.
- `TestKillTimedOutProcessPublic` is `tests/mcp_servers/shell/test_subprocess_runner.py:48-63`; its pins are the unconditional kill call at `:55` and the already-gone case.
- The pins in that class are the unconditional kill call at `:55` and the already-gone case; row 20 replaces them.
- The spawn-failure path records the spawn evidence so the mapping can report `spawn_failed` as a post-launch fact, and `side_effect_applied` stays false there (REQ-008).
- `preexec_fn` applies the limits through `make_preexec` (`scripts/mcp_servers/shell/subprocess_runner.py:82-87`); the runner records the signal, not the limit that caused it, so UNK-01 stays an attribution rule in the mapping.

### Companion test files
N/A: Plan row 20 (`tests/mcp_servers/shell/test_subprocess_runner.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- The return shape is used by `ShellService` (row 7) and by `tests/mcp_servers/shell/test_subprocess_runner.py`; both change in the same unit, so the current suite cannot pass until both land.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- `tests/mcp_servers/shell` currently passes 197 tests (the Plan recorded 147, which is stale as of 2026-12-08); the pins replaced by row 20 are the public-kill pins only.

## Security considerations
- Partial output is bounded so a long-running command cannot grow the record past the configured cap, and the record carries no environment values (`docs/91_security/security_01_architecture-and-trust-boundaries.md`).

## Rollback considerations
N/A: revert the commit; the record shape is read by rows 4 and 7, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/subprocess_runner.py`, `uv run mypy scripts/mcp_servers/shell/subprocess_runner.py`.
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Each termination step is recorded, the timeout path keeps bounded partial output, an unconfirmed exit is its own kind, resources are released on every path, and one policy-aware kill path exists (REQ-001, REQ-002, REQ-003, REQ-013, AC-1, AC-2, AC-3, AC-7, AC-11).

## Out of Scope
- The mapping from a process record to the outcome and code (row 4).
- The service that consumes the record (row 7).
- The resource-limit values themselves, which are configuration read by `set_resource_limits` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:398`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-163000 | 20261208-165000 | Step 3b corrections recorded: the timeout path reads through an incremental accumulator rather than proc.communicate(), because a cancelled communicate() task cannot expose bytes it already consumed, so partial output survives as the record's stdout and stderr (REQ-002); run_subprocess takes max_output_bytes as an argument because the effective cap is the caller's value at scripts/mcp_servers/shell/shell_service.py:551 and the row 5 record has no truncation field; the readers have no public close, so the read task is cancelled, the readers are marked at EOF, and the pipe transports close when the process is reaped (REQ-003). Implemented: run_subprocess returns the ShellProcessRecord type from row 5, the kill path records each step performed (graceful_signal, forced_kill, final_wait) and reports whether the final wait confirmed the exit, the swallowed final wait is now reported as the unconfirmed kind, the spawn-failure path records the record with no spawn evidence, and the public unconditional kill method is removed (REQ-013). Attribution stays in the mapping: the runner records the observed signal and resource_limit_kill only for SIGXCPU and SIGXFSZ (UNK-01). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Plan row 20 (tests/mcp_servers/shell/test_subprocess_runner.py) carries its own procedure document, including the replaced public-kill pins and the resource-cleanup case, so no test is written here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-165000 | 20261208-222000 | Re-run 2026-12-08 after plan row 20 landed: tests/mcp_servers/shell/test_subprocess_runner.py passes 13 tests, so the 7 pins that blocked this step are gone. Passing for this file alone: ruff format --check, ruff check, bandit 0 findings, check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table_check, and run_validation_gates; lint-imports 10 kept 0 broken; mypy reports no issues on the file. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is rows 29 and 32 of the Plan, not this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | `tests/mcp_servers/shell/test_subprocess_runner.py` fails at 7 pins that assert the pre-execution shape this row changes: the public unconditional kill method, the swallowed final wait, and the private kill pins that now need the recorded steps. Plan row 20 (procedure 20) owns those pins, so the step is re-run after procedure 20 lands. | Yes | 2026-12-08 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-013
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`
