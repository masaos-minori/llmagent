## Goal
Make the runner the place that records how a process ended: keep the partial output on the timeout path, record each kill step, distinguish an unconfirmed exit from a confirmed one, release resources on every path, and remove the duplicated unconditional kill path (REQ-001, REQ-002, REQ-003, REQ-013).

## Scope
**Release unit**: Outcome vocabulary and mapping
One runner module. It produces the typed process record defined by row 5; it does not decide the outcome or the code, which is row 4's mapping.

## Assumptions
- The timeout path discards output today: `run_subprocess` returns `b"", b"", True` (`scripts/mcp_servers/shell/subprocess_runner.py:84-86`), so the bytes `communicate()` had already delivered are lost when `asyncio.wait_for` cancels the task.
- The final `wait` timeout is caught and ignored (`scripts/mcp_servers/shell/subprocess_runner.py:110-113`), so an exit that cannot be confirmed is reported as a normal completion; this is the evidence REQ-001 separates as its own termination kind.
- Two kill paths coexist: the policy-aware `_kill_timed_out_process` (`:89-114`) and the unconditional public `kill_timed_out_process` (`:42-49`). The public method has no production caller besides the `ShellService` wrapper (`scripts/mcp_servers/shell/shell_service.py:435-437`), which row 7 removes (REQ-013).
- Output stays bounded by the configured limit through `truncate_output` (`scripts/mcp_servers/shell/subprocess_runner.py:116-122`).
- Attribution of a resource-limit death from the parent is limited to the CPU-time and file-size signals (UNK-01); the runner records the signal it observed, and the mapping decides the code.
- `tests/mcp_servers/shell/test_subprocess_runner.py` is the test row for this row and carries its own design decisions (the replaced public-kill pins and the resource-cleanup case), so it is covered by its own document (Plan row 20) rather than as a companion here.

## Design decisions
- The runner returns the typed process record instead of the four-value tuple, because the record is what carries the termination kind, the kill steps, and the exit evidence together (REQ-004).
- Partial output is read from the pipes that were already delivered before the wait timed out, so the record holds the bytes the process actually wrote; the bound is the same `truncate_output` rule, so the record cannot exceed the configured cap (REQ-002).
- Kill steps are recorded as data (graceful signal, forced kill, final wait) rather than logged, so the mapping can read the evidence without parsing a log line.
- An unconfirmed exit is a termination kind, not a fallback value: a process that is killed and never reaped is reported as `termination_unconfirmed`, which is a no-auto-retry member (REQ-007).
- The single kill path is the policy-aware one; removing the public unconditional method closes the case where a caller could kill without honoring `kill_policy` (REQ-013).
- Resource release is on every path, including the timeout and spawn-failure paths: the `communicate()` task is cancelled, the pipe transports are closed, and the process group is accounted for (REQ-003).

## Alternatives considered
- Keep the public kill method as a thin alias to the policy-aware path: rejected, because REQ-013 asks for one policy-aware path, and an alias keeps an unconditional kill reachable from the service.
- Report a lost final wait as a signal-exit kind with a non-zero code: rejected, because the parent has no exit evidence in that case, and the plan separates evidence from inference.

## Implementation
### Target file
`scripts/mcp_servers/shell/subprocess_runner.py`
### Procedure
1. Change `run_subprocess` to return the typed process record from row 5, filled with the observed termination kind, the exit evidence, the recorded kill steps, and the bounded partial output (`scripts/mcp_servers/shell/subprocess_runner.py:54-86`).
2. On the timeout path, keep the output the pipes already delivered and bound it with `truncate_output` (`:116-122`) instead of returning empty bytes (REQ-002).
3. Record each kill step performed in `_kill_timed_out_process` (`:89-114`) — graceful signal, forced kill, final wait — as data on the record.
4. Report a final `wait` that times out as `termination_unconfirmed` rather than swallowing the timeout (`:110-113`) (REQ-001).
5. Cancel the `communicate()` task and close the pipe transports on the timeout path, and account for the process group on the spawn-failure path (REQ-003).
6. Remove the public `kill_timed_out_process` method (`:42-49`) and keep the policy-aware path as the only kill path (REQ-013).

### Method
Return-shape change and path consolidation inside one module; no logging, no outcome decision.

### Details
- The blast radius of removing the public method is two call sites: the `ShellService` wrapper (row 7) and `tests/mcp_servers/shell/test_subprocess_runner.py:48-63` (`TestKillTimedOutProcessPublic`, `:55` and the already-gone case), both in the same release unit.
- The spawn-failure path records the spawn evidence so the mapping can report `spawn_failed` as a post-launch fact, and `side_effect_applied` stays false there (REQ-008).
- `preexec_fn=make_preexec(...)` (`:75-77`) applies the limits; the runner records the signal, not the limit that caused it, so UNK-01 stays an attribution rule in the mapping.

### Companion test files
N/A: Plan row 20 (`tests/mcp_servers/shell/test_subprocess_runner.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- The return shape is used by `ShellService` (row 7) and by `tests/mcp_servers/shell/test_subprocess_runner.py`; both change in the same unit, so the current suite cannot pass until both land.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- `tests/mcp_servers/shell` currently passes 147 tests; the pins replaced by row 20 are the public-kill pins only.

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
- The resource-limit values themselves, which are configuration read by `set_resource_limits()` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:201`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | The runner records the observed signal; the attribution rule for `resource_limit_exceeded` is UNK-01 and lives in row 4. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 20 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 29 of the Plan. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-013
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`
