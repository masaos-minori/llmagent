# Procedure 10 — `tests/agent/test_tool_loop_guard_wiring.py`

## Goal

Make the cross-call visibility pin deterministic under the row 07 offload: replace the fixed-sleep
observation with a recorded-completion event, so the assertion states the ordering fact rather than
racing the scheduler (REQ-007).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): execute after rows 01-09 (the offload that changed the observation point is already landed)
changed the observation point is already landed).

## Assumptions
- Red baseline recorded 2026-12-22: under CPU contention (8 parallel processes) the `[False]`
  parametrization failed 4/8 with `assert [0] == [2]`; the same test at `HEAD` (before row 07) passed
  6/6 under the same contention, and passes 5/5 in isolation here.
- Mechanism: row 07 made `record_tool_exec` an awaited offload (`scripts/agent/tool_runner.py:412-414`),
  so `guard.record_tool_result` (`scripts/agent/tool_runner.py:437`) runs after an executor round trip;
  the third call can observe before the earlier calls' increments land.
- `record_tool_result` is the counting seam for non-error results; `_empty()` is non-error, so the
  counting path is the same as the production path.

## Design decisions
- Virtualize the timing boundary instead of widening the sleep: the third call waits on an
  `asyncio.Event` set after the second earlier call's `record_tool_result` completes, then reads
  `guard._empty_result_counts`. The assertion keeps the pinned property — counts recorded by earlier
  calls of the same batch are visible to a later call before that call records its own result — and
  no timing constant remains, so the pin cannot pass by scheduling luck.
- Seam patching follows the suite's existing style using the `monkeypatch` fixture on the guard
  instance (`monkeypatch.setattr(guard, "record_tool_result", wrapper)`), which avoids the
  method-assignment mypy finding that direct assignment produces.
- Both parametrizations keep the same shape: in serial mode the event is already set by the earlier
  calls before the third call observes, so the test stays single-pass and no branch is added.
- The module docstring gains one clause naming the deterministic boundary, since the file's premise is
  "at the moment the result is produced" and the fix makes that moment observable.

## Alternatives considered
- Order-tolerant assertion (accept 0 or 2, assert only the final count): rejected by the owner on
  2026-12-22 — it removes the race but stops pinning cross-call visibility.
- Widening the sleep constant: rejected — a larger timing constant is still a race, just a slower one.
- Reverting the row 07 call site to a synchronous `record_tool_exec` in `scripts/agent/tool_runner.py`:
  rejected — it restores determinism by undoing the shipped offload intent.
- Treating the failure as a flake and deferring to a follow-up issue: rejected — the determinism loss is
  introduced by this batch's own change, so it is fixed inside the batch.

## Implementation
### Target file
`tests/agent/test_tool_loop_guard_wiring.py`

### Procedure
- In `TestRecordedWhileBatchIsStillRunning.test_earlier_empty_results_are_visible_to_a_later_call`,
  add the `monkeypatch` parameter, wrap `guard.record_tool_result` to append the post-increment count
  and set an `asyncio.Event` when the second earlier call has recorded, and replace
  `await asyncio.sleep(0.01)` with `await event.wait()` before reading the guard count.
- Keep `assert seen_by_third_call == [2]` and `assert guard._empty_result_counts[TOOL] == 3`.
- Add the docstring clause per Design decisions.

## Compatibility considerations
- No production change; `scripts/agent/tool_runner.py` and `scripts/agent/tool_loop_guard.py` stay as
  landed by rows 07 and 01.
- The test file stays in its current taxonomy class (no new marker); `check_test_taxonomy.py` must
  remain green.
- Do not weaken the assertion; an order-tolerant assertion was rejected by the owner on 2026-12-22.

## Security considerations
N/A.

## Rollback considerations
Restore the fixed-sleep observation (`git checkout -- tests/agent/test_tool_loop_guard_wiring.py`); the
race returns under contention, so rollback is only for re-analysis, not for passing the suite.

## Validation plan
- Red baseline already recorded; re-verify the fixed shape under contention: 8 parallel processes,
  expect 8/8 pass, then x3 stability reruns of the same contention run.
- Per-file gates: ruff (`format --check` + `check`), `check_test_taxonomy.py`, `check_docstrings.py`,
  `check_module_size.py`, `check_mock_patch_targets.py`.
- Batch-end gate (shared with Batch 7): `uv run python tools/run_validation_gates.py --full --only
  pytest,diff-cover`, diff coverage ≥ 90%, plus `uv run lint-imports`.

## Completion criteria
The `[False]` parametrization is deterministic under contention (8/8 plus x3 reruns), the assertion is
unchanged, per-file gates green, and the shared batch-end full-suite run passes.

## Out of Scope
- Production ordering behavior; the guard's counting semantics; `tests/agent/test_tool_runner.py` and
  `tests/agent/test_turn_path_write_offload.py`.
- Any change to the row-07 call site in `scripts/agent/tool_runner.py` (the offload is the intended
  shipped behavior).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Event-based boundary landed as specified: `monkeypatch` wrap records the post-increment count and sets an `asyncio.Event` when the second earlier call has recorded; fixed `asyncio.sleep(0.01)` replaced with `await event.wait()`; both cited assertions kept. Deviation: added order pin `assert recorded_counts == [1, 2, 3]` (:143), beyond the procedure's cited assertions. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is the test itself. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Red baseline 4/8 under contention (`assert [0] == [2]`); HEAD 6/6; fix verified 24/24 under contention (2026-12-22). Per-file gates green; `mypy` 8 findings identical to the pre-change baseline, no new suppression. Batch-end rerun after the fix: Pass, exit 0, captured at `/tmp/opencode/full_gate4.log` (the earlier captured-less Fail `full_gate3.log` was re-verified by a green manual full run, 20282 passed, junit `/tmp/opencode/junit2.xml`). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Out of scope for this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure (amendment)
- **Requirement ID**: REQ-007
- **Source issue**: N/A: this amendment came from the Batch 7 batch-end gate failure, not from a new issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md` (amended 2026-12-22, scope class, owner-approved)
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Related target files**: `tests/agent/test_tool_loop_guard_wiring.py`
