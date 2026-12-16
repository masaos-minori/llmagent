## Goal

- Land the failing-first proof one commit before the change: add `test_save_phase_grouped_counts_and_logs_invalid_role` (new) asserting counter 1, one aggregate warning naming the invalid count, returned count 1, and exactly one written row for the group `[("tool", "t", None, "x"), ("bogus", "b", None, None)]` (REQ-006).

## Scope

**Release unit**: failing test + helper extraction + accounting change

## Assumptions

- Verified at HEAD 146f02001 (1116 lines, 79 tests): `TestSavePhaseGrouped` is `:990-1040` (tests `:991`, `:1002`, `:1008`, `:1014`, `:1020`, `:1035`); the no-connection test `test_all_invalid_roles_returns_without_write` is `:1014-1018`; `TestInsertedRowCounts` is `:1042-1099`; the counter/strict pins are `TestCountersAndStrictMode` `:260-307` (`:266`, `:277`, strict trio `:290-307`, `test_non_strict_mode_does_not_raise` `:303-307`); the `None`-return pins are `~:626-660`.
- At execution time the file already carries the `sessrev013` fixture migration (procedure `implementations/20261216-044110_07_tests_agent_test_session_message_repo.py.md`: `_SCHEMA_SQL` and `_FakeSQLiteHelper` come from `tests.agent._session_test_store`); the new test consumes those same fixtures and the `grouped_repo` fixture pattern of `:1020-1041`, and the test count baseline is 79 + 1 = 80.
- Re-measured at HEAD 3aafab2ae (execution anchors; the file is 1044 lines, not 1116 - the `sessrev013` fixture migration this bullet anticipates compressed it): `TestSavePhaseGrouped` `:918-967` with the `grouped_repo` fixture at `:696-717`, the no-connection test `:942-946`, `TestInsertedRowCounts` `:970-1026`, `TestCountersAndStrictMode` `:188-240`, the `None`-return pins `~:554-590`; the collected baseline re-captured at 79 exactly as the Plan predicted.
- The validation plan runs the new test via `uv run pytest tests/agent/test_session_message_repo.py::TestSavePhaseGroupedAccounting -q` (class name as landed) before the code change and expects the recorded failure (counter flat, no log).
- Commit order is the Plan's Dependency graphing: commit 1 (phase 2) adds the failing test (its message records the failure mode - counter flat, no log); commit 2 (phase 3) is the helper extraction plus the four routings plus the save_phase_grouped accounting in one commit so the suite is green again; commit 3 (phase 4) is the doc prose. Phases 2-3 are Release unit 1 and revert together; phase 1 is baseline capture, phase 5 the gates.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the three target files; the entry points are `save()` `:74-112`, `save_many()` `:114-166`, `replace_messages()` `:168-216`, `save_phase_grouped()` `:390-427` (`scripts/agent/session_message_repo.py`, 508 lines); `TurnPersistence._validate_phase_group` is `scripts/agent/turn_persistence.py:130-146` and the boundary-side `user` default `:233`.

## Design decisions

- One new test class holding exactly one test, placed after `TestSavePhaseGrouped`, so the accounting rule gets its own named home without touching the six existing grouped tests (REQ-006: the 79 existing tests stay byte-identical).
- The warning assertion targets the stable substring `invalid roles` rather than the whole sentence, leaving `UNK-02`'s wording choice open (Plan Unknowns resolution).

## Alternatives considered

- Extend `TestSavePhaseGrouped.test_skips_invalid_roles` (`:1002`): rejected - AC-5 pins the existing tests byte-identical and the new rule needs a failing-first commit of its own.

## Implementation

### Target file
`tests/agent/test_session_message_repo.py`

### Procedure

1. In commit 1 (Plan phase 2): add the test class and test following the `grouped_repo` pattern; run `uv run pytest tests/agent/test_session_message_repo.py::TestSavePhaseGroupedAccounting -q`, confirm the failure (counter flat, no log), and record the failure mode in the commit message.

### Method

- One added test; no assertion edits elsewhere.

### Details

- Assertions: `stat_skipped_invalid_role == 1`; the returned count is `1`; the DB rows via the fake show exactly one row (`tool` kept, `bogus` dropped); caplog contains one warning naming the invalid count.

## Compatibility considerations

- On pre-change code the test fails - that is the intended sequencing; the suite is red only within commit 1 and green from commit 2 (Release unit 1).

## Security considerations

- Test addition only.

## Rollback considerations

- Commit 1 reverts last (below commit 2); reverting it alone makes commit 2 untested.

## Validation plan

- `uv run pytest tests/agent/test_session_message_repo.py -q`: 80 collected (baseline + 1 from commit 2 onward), all pass (AC-2).
- `git diff`: only the added class/test (REQ-006).

## Completion criteria

- The accounting rule has a named failing-first test that pins counter, warning, return count, and written-row count for `save_phase_grouped()` (REQ-006; AC-2).

## Out of Scope

- the six `TestSavePhaseGrouped` tests, `TestInsertedRowCounts`, the counter/strict pins, and the `sessrev013` fixture migration already landed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing accounting test and record its failure mode in commit 1 | Completed | — | 2026-12-16 | REQ-006; commit 02ec312d8 failing-first (assert 0 == 1 counter flat, no log) |
| 2 | Confirm the class passes from commit 2 onward at baseline + 1 | Completed | — | 2026-12-16 | module 79 to 80 from commit 1d9068ba5 (AC-2); existing 79 byte-identical |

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
- **Source issue**: issues/20261214-111826_sessrev002_single-owner-message-writes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-184155_sessrev002_single-owner-message-writes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-061802
- **Related target files**: `tests/agent/test_session_message_repo.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 3aafab2ae: -72-line shift recorded (annotation bullet) - the file is 1044 lines (`sessrev013` fixture migration landed as the Assumptions bullet anticipated); execution anchors `TestSavePhaseGrouped` `:918-967`, `grouped_repo` fixture `:696-717`, no-connection test `:942-946`, `TestInsertedRowCounts` `:970-1026`, `TestCountersAndStrictMode` `:188-240`, `None`-return pins `~:554-590`; collected baseline 79 as predicted.
- Executed in commit 02ec312d8 (commit 1, failing-first): `TestSavePhaseGroupedAccounting` with exactly one test added immediately after `TestSavePhaseGrouped`, consuming the `repo` fixture (`:50-62`) and caplog. Recorded HEAD failure mode: `assert 0 == 1` on `stat_skipped_invalid_role` (counter flat) and no log record - the returned count 1 passed pre-change, so the counter assertion is the pin that catches the silent skip.
- Turned green by commit 1d9068ba5: module 79 to 80 passed; the warning assertion is worded on the stable substring `invalid roles` plus the count digit (UNK-02 open at writing); the 79 existing tests stayed byte-identical (REQ-006, AC-2). Full gates Pass at base 3aafab2aeda9942b5888d529c068e228b07597ef (tests/agent 5771 = baseline + 1).
