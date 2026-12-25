## Goal

- Satisfy REQ-006: replace the `assert True` at
  `tests/agent/test_orchestrator_bg_failure_threshold.py:233` (in
  `test_exception_in_on_error_logged_not_propagated`) with the ERROR-record assertion,
  so the log contract of `scripts/agent/bg_task_monitor.py` is pinned (`AC-2`, `AC-6`,
  `AC-7`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The module's logger `agent.bg_task_monitor` has `propagate = False`
  (`scripts/agent/bg_task_monitor.py:22` builds it through `shared.logger.Logger`,
  which calls `logging.getLogger(name)` and sets `propagate = False`), so pytest's
  `caplog` root handler cannot see these records; the def must attach its own capturing
  handler to the named logger.
- `logging` is already imported at `tests/agent/test_orchestrator_bg_failure_threshold.py:6`.
- The production log call sits at `scripts/agent/bg_task_monitor.py:206` with the
  message prefix `Failed to notify user of background task failure`.

## Design decisions

- Attach a capturing handler to `logging.getLogger("agent.bg_task_monitor")`, remove it
  after the def so later defs are unaffected, and assert: exactly one record at level
  `ERROR`, its message starts with `Failed to notify user of background task failure`,
  and its formatted text contains the callback's exception class name (`RuntimeError`).
- Asserting a rendered message is weaker than asserting a value, so the def also keeps
  the existing no-propagation behavior check by calling `monitor.on_task_done(task)`
  outside any `try`.
- The prefix is the pinned part: a wording change in `bg_task_monitor.py` is exactly the
  change the pin is meant to notice (the Plan's risk note).

## Alternatives considered

- Assert the whole rendered line — rejected: brittle to any wording change beyond the
  contract; the def asserts the prefix plus the exception class name instead.
- Use `caplog` — rejected: the logger's `propagate = False` keeps records away from the
  root handler, so a named-logger handler is required.

## Implementation

### Target file
`tests/agent/test_orchestrator_bg_failure_threshold.py` (Modify)

### Procedure

1. In `test_exception_in_on_error_logged_not_propagated`, attach a list-appending
   `logging.Handler` to `logging.getLogger("agent.bg_task_monitor")` before
   `monitor.on_task_done(task)` and detach it after (try/finally or a fixture teardown).
2. Replace `assert True` at `:233` with the record assertions: one `ERROR` record, the
   message prefix, and the exception class name in the formatted text.
3. Keep `monitor.on_task_done(task)` outside any `try` (the no-propagation check).

### Method

Test-side only; the production module is untouched except for the temporary mutation
run (`AC-7`).

### Details

The captured records are read via `record.getMessage()` for the prefix and via the
formatted record text for the exception class name. The def keeps its name, its
`_make_ctx()`/`_await_raising` scaffolding, and its `BgTaskMonitor` construction unchanged.

## Compatibility considerations

- No production symbol changes; the consumer scan is not triggered.
- The handler is removed within the def, so no record leakage affects later defs in the
  module or in other modules.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/agent/test_orchestrator_bg_failure_threshold.py` restores the
def. The repair lands in the Phase 3 commit (`AC-13`).

## Validation plan

- `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q` → 17 defs
  pass (17 collected at the plan-time HEAD); the strengthened def fails when the log
  message prefix is mutated.
- Mutation (`AC-7`): change the log prefix at `scripts/agent/bg_task_monitor.py:206` on
  the working tree → the def fails; revert with
  `git checkout -- scripts/agent/bg_task_monitor.py`.
- `uv run ruff check tests/agent/test_orchestrator_bg_failure_threshold.py` and
  `uv run ruff format --check tests/agent/test_orchestrator_bg_failure_threshold.py` → clean.

## Completion criteria

- `AC-2`: the `assert True` at `:233` is gone.
- `AC-6`: no pass-only handler remains in the def.
- `AC-7`: the def fails under the named production mutation and passes after the revert.

## Out of Scope

- No other def in the module is touched.
- The production log wording is not edited (the mutation run is reverted before the
  commit).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-150133 | 20261225-150151 | Files: tests/agent/test_orchestrator_bg_failure_threshold.py REQ-006 ERROR-record assertion implemented; own handler on agent.bg_task_monitor; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-150151 | 20261225-150151 | Module: 17 collected/17 passed; AC-7 mutation (log prefix changed) failed the def, revert restored pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/agent/test_orchestrator_bg_failure_threshold.py`
