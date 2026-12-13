## Goal
Make the failure of `test_the_limit_signal_the_runner_applies_is_recorded_as_the_limit_kind` in `tests/mcp_servers/shell/test_subprocess_runner.py` print the whole process record, so a CI run shows the return code, signal number, and stderr of the failing call (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/shell/test_subprocess_runner.py` only. Source: the frozen Plan `plans/20261213-160010_shellci002_shell-limit-signal-ci.md`.
- No file under `scripts/` changes; the two assertions keep their conditions.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and `tools/compute_plan_dependency_order.py` reports it ready. `tools/check_evidence_freshness.py check` exited 0 (12 unchanged, 0 changed), so the Plan's claims were not re-verified in full; the test body was read again in this cycle: the call is made with the file-size limit patched to 1 MB, and the two assertions on `termination_kind` and `signal_number` follow it directly.
- Overlap judgment: `tools/check_plan_target_overlaps.py` lists no overlap that names this Plan.
- `ShellProcessResult` is a frozen dataclass, so `repr(record)` includes the return code, the signal number, and the stderr bytes; an assertion message that is the record makes pytest print them with its own comparison text.
- The change is a diagnostic: the CI run after the push either prints the record of a failing call or shows the test passing (Plan Unknowns UNK-01 and UNK-02, resolved in Plan Phase 2, which is not part of this procedure).

## Design decisions
- The message is the record itself (`assert cond, record`), not a formatted string, so no new formatting code is added and the conditions do not change.
- Only the two assertions that can fail on this CI cause get the message: the kind and the signal. The `kill_steps` and file-size assertions stay as they are.

## Alternatives considered
N/A: the Plan's Design section fixes the approach.

## Implementation
### Target file
`tests/mcp_servers/shell/test_subprocess_runner.py`

### Procedure
1. Re-read the test before editing.
2. Change `assert record.termination_kind == "resource_limit_kill"` to `assert record.termination_kind == "resource_limit_kill", record`.
3. Change `assert record.signal_number == signal.SIGXFSZ` to `assert record.signal_number == signal.SIGXFSZ, record`.
4. Verify the diagnostic: temporarily change the expected kind in the first assertion (for example to `"signal_exit"`), run `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0 -k limit_signal`, and record the part of the output that shows the record. Revert the temporary edit and run `git diff` to confirm only the two messages remain.
5. Run the module and confirm the test passes with the real expected value.

### Method
Two assertion messages; no other change.

### Details
- The temporary edit of step 4 is never committed: the Plan's `AC-2` requires the two conditions to be unchanged, so read the final diff before Step 3e.
- Keep the test's comment and call as they are.

## Compatibility considerations
N/A: a test assertion message; no behavior changes.

## Security considerations
N/A: no secret or network access; the record holds the child's stderr from a `dd` call, which carries no secret.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0`: 19 passed.
- The temporary edit of step 4: the failure output prints the record with the return code, signal number, and stderr; recorded in the Notes, then reverted.
- `uv run ruff format --check` and `uv run ruff check` on the file; `uv run pytest tests/mcp_servers/shell -q`.
- `uv run python tools/run_validation_gates.py` (fast mode): passes for the changed file.

## Completion criteria
- Both assertions carry the record as their message and their conditions are unchanged.
- The diagnostic output was shown by the temporary edit, which is reverted.
- The test passes on the development host and `git diff --stat` lists only this file.

## Out of Scope
- Reading the CI result and filing the follow-up issue (Plan Phase 2, after the push).
- Any change under `scripts/`, widening `RESOURCE_LIMIT_SIGNALS`, and skipping or deselecting the test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the record as the message of the two assertions and verify the output with a temporary edit that is reverted | Completed | 20261213-162657 | 20261213-162748 | Step 2 clean (structure, stale) Files: tests/mcp_servers/shell/test_subprocess_runner.py (the record is the message of the assertions on termination_kind and signal_number in the limit-signal test, plus a two-line comment). Diagnostic verified with a temporary edit of the expected kind, reverted: the failure printed ShellProcessResult(termination_kind='resource_limit_kill', returncode=-25, signal_number=25, kill_steps=(), stdout=b'', stderr=b''...). Final diff holds only the two messages and the comment |
| 2 | Run the module tests, the static checks, and gates per Validation plan | Completed | 20261213-162748 | 20261213-163406 | ruff, gates pass; module 19 passed, shell directory 365 passed; waits for the full suite Full suite 19558 passed and 5 failed - 4 baselined (legacy memory surface inventory) and test_dlq_loop_logs_outbox_and_reconcile_activity, a known load-dependent flake that passes alone and with its module (11 passed) and is unrelated to the shell test. diff-cover reports no lines with coverage information because only tests/ changed |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261213-153620_shellci002_shell-limit-signal-ci.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-160010_shellci002_shell-limit-signal-ci.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-161023
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`
