## Goal

- Satisfy REQ-007: rewrite
  `tests/agent/commands/test_agent_cmd_session.py::TestCmdSessionRecover::test_recover_with_backup_path`
  (`:1588-1604`) without the `except Exception: pass` swallow, and assert the recorded
  call, the reported job, and the output word (`AC-6`, `AC-7`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The production recover path calls `recover_session("/path/to/backup.db",
  stop=<threading.Event>)` once and reports a COMPLETED job whose output contains
  `recovered`: the Plan's probe recorded
  `call('/path/to/backup.db', stop=<threading.Event ...>)` with `call_count 1` and the
  output block (`recover completed`, `recovered`).
- `JobState` is already imported at `:34`; the `_reported_job` helper is at `:190`; the
  passing neighbor `test_recover_success` at `:1572` shows the shape to mirror.
- `ANY` is not yet imported; the module's `unittest.mock` import statement at
  line 15 imports `AsyncMock`, `MagicMock`, and `patch` — add `ANY` to it.

## Design decisions

- Replace the positional-only `assert_called_once_with("/path/to/backup.db")` (which
  sat inside the swallow) with
  `recover_session.assert_called_once_with("/path/to/backup.db", stop=ANY)` — matching
  any `threading.Event` instance: the assertion names the shape, not the `Event`
  identity.
- Read the job through the module's own `_reported_job(out,
  cmd._ctx.services.job_registry)` and assert `job.operation == "recover"` and
  `job.state is JobState.COMPLETED`; assert `"recovered" in out` — the same shape the
  passing neighbor `test_recover_success` at `:1572` asserts.
- If the def does not pass after the swallow is removed, that is a production finding
  recorded in the Blocker Log and filed as a separate Issue; the Issue's Constraints
  forbid fixing it here, and the swallow is not re-added.

## Alternatives considered

- Keep the swallow with a narrower exception — rejected: any swallow re-introduces the
  vacuous-pass shape this row exists to remove.
- Assert the `Event` identity — rejected: the probe evidence names the shape; identity
  would pin an implementation detail.

## Implementation

### Target file
`tests/agent/commands/test_agent_cmd_session.py` (Modify)

### Procedure

1. Add `ANY` to the `unittest.mock` import at `:15`.
2. In `test_recover_with_backup_path`: remove the `try`/`except Exception` wrapper;
   keep `await cmd._cmd_session("recover /path/to/backup.db")` inside the
   `patch("agent.commands.db_session_ops.DbMaintenanceService")` block.
3. After the call: `out = capsys.readouterr().out`;
   `mock_svc.recover_session.assert_called_once_with("/path/to/backup.db", stop=ANY)`;
   `job = _reported_job(out, cmd._ctx.services.job_registry)`; assert
   `job.operation == "recover"` and `job.state is JobState.COMPLETED`; assert
   `"recovered" in out`.

### Method

Mirror the passing neighbor `test_recover_success` (`:1572-1585`) exactly, with the
backup-path call and the `stop=ANY` keyword added to the recorded-call assertion.

### Details

The def's local `from unittest.mock import patch` stays; `ANY` resolves from the module
import at `:15`. `JobState` resolves from the existing import at `:34`. The def's
`capsys` fixture and `self._make_recovery_result(True, "restored")` stub stay unchanged.

## Compatibility considerations

- The def's name is unchanged; no other file references the swallow or the old
  assertion shape.
- The module is in `tools/test_taxonomy_baseline.txt` only via its markers, which this
  row does not touch.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/agent/commands/test_agent_cmd_session.py` restores the def. The
repair lands in the Phase 3 commit (`AC-13`).

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` → 92 defs pass
  (92 collected at the plan-time HEAD); the repaired def asserts the recorded call with
  no swallow.
- Mutation (`AC-7`, scratch copy inside the same directory): change one asserted value
  (e.g. the expected path or the output word) → the def fails; unlink the scratch copy.
- `uv run ruff check tests/agent/commands/test_agent_cmd_session.py` and
  `uv run ruff format --check tests/agent/commands/test_agent_cmd_session.py` → clean.

## Completion criteria

- `AC-6`: no pass-only handler or swallow remains in the def.
- `AC-7`: the def fails under its named mutation.
- The module passes in full (92 defs).

## Out of Scope

- No other def in the module is touched.
- A production defect in the recover path, if one surfaces, is filed as a separate
  Issue, not fixed here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-150323 | 20261225-150338 | Files: tests/agent/commands/test_agent_cmd_session.py REQ-007 rewrite: swallow removed, ANY added to :15 import; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-150338 | 20261225-150338 | Module: 92 collected/92 passed; AC-7 scratch-copy mutation (wrong path) failed the def, scratch unlinked |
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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
