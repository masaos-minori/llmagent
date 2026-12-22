# Close the cancellation window that leaves a workflow task pending

## Priority
Medium

## Summary
Two cancellation tests in `tests/agent/test_orchestrator.py` fail nondeterministically in the
parallel full-suite run and pass in isolation. Their failure signature shows a turn-entry
cancellation that records no status at all, leaving the created `tasks` row at `pending`.
Reproduce the window, decide the outcome it must produce, make the adapter record it, and make
the two tests cancel on an observable progress point instead of a wall-clock delay.

## Background
- Discovered during the end-of-batch full-suite verification while closing the memo3 batch
  (flowrev001 Batch 7 and replrev003) on `master` (`Operationally observed`).
- Two consecutive full-suite runs on the same tree: the first ended `2 failed, 20266 passed,
  1 skipped`, the second `20268 passed, 1 skipped`. The two failures were
  `tests/agent/test_orchestrator.py::TestTaskStatusPerTurnOutcome::test_cancellation_records_halted_and_propagates`
  and `::TestTurnFailureKinds::test_cancellation_halt_write_is_adapter_owned`.
- Both tests pass in isolation (`2 passed` on a direct targeted run), and the whole file passes
  repeatedly (`149 passed` across three runs) (`Operationally observed`).
- Failure signatures: `assert store.task_status() == "halted"` saw `pending`, and
  `assert store.calls == ["running", "halted"]` saw an empty list. The task row therefore
  existed while no `update_task_status` call reached the probe store. The `pending` default of a
  freshly inserted row is `Explicit in code` in `scripts/agent/workflow/task_ops.py`.
- `WorkflowEngineAdapter.execute_turn` awaits task creation through the dedicated single worker
  (`await run_store_call(self._init_workflow_task, ...)`) and binds the result to the local
  `task` only after that await resumes; the `finally` block's `_record_exit_status` returns early
  when `task is None` (`Explicit in code`). A `CancelledError` delivered at that await records
  nothing. That the observed failures come from exactly this window is `Needs confirmation` and
  is the first thing to reproduce.
- Batch 7 landed the single-worker store offload (`scripts/shared/store_offload.py`) together
  with the owner decision that the adapter's cancel-boundary status write stays synchronous; that
  decision is the named threading exception in
  `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` and is recorded in the
  Execution Status row of `implementations/done/20261222-102347_03_scripts_agent_workflow_engine_adapter.py.md`
  (`Explicit in code`, `Explicit in docs`).
- The status contract has two rows that do not agree on this window: the Task Status Transitions
  table in `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` records a turn
  "cancelled while a stage is running" as `halted`, its notes say the adapter makes exactly two
  `halted` writes including "a cancellation at any point after the task row exists", and a
  separate row says a creation or activation failure before the engine starts leaves `pending`
  with no status write (`Explicit in docs`). A cancellation during turn-entry init sits between them.
- Both tests decide when to cancel by a fixed `await asyncio.sleep(0.05)` and never observe turn
  progress, while other modules under `tests/agent/` already synchronize with `asyncio.Event`
  instead of a fixed delay (`Explicit in code`).

### Verification results (2026-12-22, issue-to-plan)

- Reproduced deterministically: blocking `audit_workflow_start` in the store worker and cancelling the turn leaves `tasks.status = pending` with no status write. The await point is `run_store_call(self._init_workflow_task, ...)`; `_record_exit_status` runs and returns early because `task is None`.
- Production reachability is confirmed: REPL Ctrl-C cancels the dispatch task (`scripts/agent/repl_input_loop.py`, `_cancel_turn`), and shutdown cancels it too.
- Owner decision (recommended option adopted): record `halted`. A created row is a row the turn owns, and the Operational Notes already state this.
- Correction: the flowrev002 plan is completed and archived, so that dependency is closed.
- New finding: `agent_03_03_turn-processing-flow-workflow-engine.md` says the preparation-failure write is not guarded, but `_run_turn_entry` guards it since `ff85b74cd`. Fix it in the same doc edit.

## Problem
- The full suite can fail on unrelated changes because of these two tests: 1 of the 2 end-of-batch
  runs failed on them, and the verification signal cannot distinguish this from a real regression.
- A cancellation that lands while the adapter awaits the offloaded task-init leaves the created
  `tasks` row at `pending` and records no terminal status for the cancelled turn
  (`Operationally observed` from the two failure signatures; the production reachability of the
  window is `Needs confirmation`).
- The status contract does not define that window, so no test pins it and the two doc statements
  disagree.
- The two tests pin their outcome to machine load rather than to the contract they claim to
  verify.

## Reason for Change
Batch 7 moved turn-entry task creation onto a dedicated single worker, which widened the interval
between the row insert and the point where the adapter holds the task object. Under a contended
`-n logical` run the two AC-8 cancellation pins now fail about half of the time, so the next
change to the same file inherits a suite that cannot tell a regression from this flake. The
cancelled-turn status vocabulary also stays undefined for one window in the doc that owns it.

## Implementation Intent
- Reproduce the failure deterministically first (`skills/python-debug-root-cause`) and confirm
  which await the cancellation lands in and whether the cancel-boundary write ran.
- Decide at the responsibility level which outcome the entry-init cancellation window must
  produce: the created row records `halted` like every other cancellation, or it stays `pending`
  like a failure that never reached the engine. Record the decision the way flowrev001 recorded
  its cancel-boundary decision.
- Make the adapter's cancellation-boundary accounting hold for the decided outcome no matter where
  inside turn-entry the cancellation lands, keeping that write synchronous at the boundary.
- Make each test cancel only after an observable progress point, so each one pins exactly one
  window, and cover the entry-init window with its own test.

## Target Files or Areas
- `scripts/agent/workflow_engine_adapter.py`
- `tests/agent/test_orchestrator.py`
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

## Required Changes
- Reproduce the two failures in a contended run and record the await point the cancellation lands
  in and whether the adapter's cancel-boundary write executed.
- Record the decided outcome for the entry-init cancellation window as an owner decision.
- Adjust the adapter's cancellation accounting so the decided outcome holds when `CancelledError`
  arrives before the local task binding completes.
- Replace the fixed pre-cancel delay in both tests with a progress signal from the stubbed execute
  stage, following the `asyncio.Event` pattern already used under `tests/agent/`.
- Add one regression test that cancels during turn-entry init and asserts the decided status and
  the adapter's write count.
- Update the status-table wording only if the decision changes what the doc claims.

## Constraints
- The cancel-boundary status write stays synchronous: no `run_store_call` wrap on
  `_record_exit_status`, and the named exception in
  `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` must remain true. It is a
  recorded owner decision (`implementations/done/20261222-102347_03_scripts_agent_workflow_engine_adapter.py.md`).
- No retry-based de-flaking and no longer wall-clock sleeps as the fix, per `skills/python-test-and-fix/SKILL.md`
  Core Testing Rules ("Strictly Forbid Flaky Fix Anti-Patterns").
- Do not change the workflow engine's own single status write per turn, the task status vocabulary
  in `scripts/agent/workflow/models.py`, or `Orchestrator._execute_turn`.
- The neighboring pinned cases keep their current outcome: `test_failure_before_engine_start_keeps_pending`
  (a pre-engine failure stays `pending`) and the `completed`, `failed` and `workflow_timeout` cases.
- Keep the parallel full-suite command of `rules/toolchain.md`; do not serialize the suite, add a
  test marker, or change xdist settings as the fix.
- The status table and the single-writer cancellation guarantee are documented contract: if the
  decision changes it, re-run `uv run python tools/check_adr_invariant_matrix.py` and the docs
  gates listed in `rules/tool-gates.md`.

## Acceptance Criteria
- `AC-1`: both named tests pass across 3 consecutive `-n logical` full-suite runs and across
  file-level runs.
- `AC-2`: the reproduction record names the await point the cancellation lands in and whether the
  adapter's cancel-boundary write ran.
- `AC-3`: a regression test pins the decided outcome for a cancellation during turn-entry init:
  the `tasks` row carries the decided status and the adapter's status-write count matches the
  documented single-writer guarantee.
- `AC-4`: neither test decides when to cancel from a wall-clock delay; each waits for an observable
  progress point with a bounded timeout.
- `AC-5`: the remaining cases of `TestTaskStatusPerTurnOutcome` and `TestTurnFailureKinds`, the
  whole `tests/agent/test_orchestrator.py`, and the full suite pass, with `diff-cover` at or above
  the threshold in `rules/toolchain.md`.
- `AC-6`: if the wording changed, the Task Status Transitions table and its Operational Notes
  state exactly one outcome per cancellation window.

## Testing Expectations
- Repeat runs of the two tests before and after the change: `-n logical` over
  `tests/agent/test_orchestrator.py` at least three times, plus isolated `-n 0` runs.
- A new regression test for the entry-init cancellation window; the existing cancellation pins keep
  their intent and only their synchronization changes.
- Full suite twice with the `rules/toolchain.md` parallel command, then coverage and `diff-cover`
  against `master`.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy scripts`, and
  `uv run python tools/run_validation_gates.py`; plus the ADR and docs gates named in Constraints
  when the contract wording changes.

## Documentation Impact
Yes, limited to contract wording. The Task Status Transitions table and the Operational Notes
sentences in `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` must state which
status a cancelled turn records for the entry-init window and why. Per `skills/DESIGN.md` "Avoid
implementation-reference duplication" and "Docs content policy — remove", record the outcome and its
boundary, not call sites, code locations, or reproduction commands. If the decision confirms the
current wording, no doc change is required and the decision is recorded in the work item only.

## Out of Scope
- The threading route of the cancel-boundary write (decided by flowrev001).
- The unguarded prep-failure `halted` write, owned by
  `plans/20261221-222400_flowrev002_unguarded-halted-write.md`.
- Startup recovery of abandoned attempt rows and lease timing.
- `scripts/shared/store_offload.py`: its worker count, its ordering guarantee, and its other call
  sites.
- Other timing-sensitive tests in the suite, xdist configuration, test markers, and the
  full-suite command.

## Dependencies
- `plans/20261221-222400_flowrev002_unguarded-halted-write.md` — `depends on` loosely: open plan,
  same file and same status-write family. No strict ordering (it guards the prep-failure write, this
  issue covers the cancellation boundary), but if it lands first re-verify this issue's evidence
  against the current source before implementing.
- `implementations/done/20261222-102347_03_scripts_agent_workflow_engine_adapter.py.md` — `depends
  on` (already landed): it records the owner decision that the cancel-boundary write stays
  synchronous and names the two offloaded call sites this issue must not re-offload.
- `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md` — `blocks` nothing here;
  its deploy hand-off step is still open and the single-worker design it landed widened this
  window. If Batch 7 is rolled back, re-verify this issue.
- `issues/done/20260927-075303_test002_flaky-tests-observed-in-full-suite-run.md` — precedent only
  (reproduce first, no retries); a different failure group, no ordering.

## Unresolved Questions
- `不明` / `Needs confirmation`: is the entry-init cancellation window reachable in a production
  turn, i.e. can a production cancellation path cancel the adapter while it awaits the offloaded
  task-init submission? If yes the priority rises, because a cancelled turn would silently record no
  terminal status.
- `不明` / `Needs confirmation`: the intended outcome of that window — `halted` (cancellation after
  the row exists, per the doc note) or `pending` (nothing reached the engine, per the doc's
  pre-engine row). Owner decision required before code changes.
- `不明` / `Needs confirmation`: whether the flake is specifically this window or general CPU
  starvation under `-n logical`. Each xdist worker process owns its own offload executor, so
  cross-process queue contention must not be assumed as the mechanism.
- `不明`: whether a stale `pending` row can ever be resumed. No production caller supplies
  `existing_task_id` today (`Explicit in code`) and the resume guard refuses only `halted`, so a
  `pending` row would not be refused. Confirm before treating the stale row as data corruption.
- Whether the progress synchronization should become a shared helper for the cancellation tests
  under `tests/agent/` or stay local to these two tests.

## AI Implementation Instruction
- Reproduce before editing: repeat the file-level parallel run until one failure is captured, and
  report where the cancellation landed and whether the cancel-boundary write executed. If it does
  not reproduce within 3 attempts, stop and report instead of changing the tests.
- Do not start with the tests: the test rewrite is valid only after the behavior decision is
  recorded.
- Keep the cancellation-boundary write synchronous; do not wrap `_record_exit_status` in
  `run_store_call` and do not re-offload the turn-entry call sites.
- Do not lengthen sleeps, add retry plugins, add markers, or change xdist settings.
- Keep the change surface to the Target Files above; do not refactor the adapter's other exit paths,
  the engine, or the store layer.
- If the fix would change what a cancelled turn records, stop and get the owner decision first: the
  status table and the ADR gates are part of that contract.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: `implementations/done/20261222-102347_03_scripts_agent_workflow_engine_adapter.py.md`
- **Generated at**: 20261222-152915
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
