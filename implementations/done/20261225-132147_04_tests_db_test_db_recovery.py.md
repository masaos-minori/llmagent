## Goal

- Satisfy REQ-005: implement the six-sample mapping assertion in
  `test_classify_error_health_invariant` (`tests/db/test_db_recovery.py:684-686`,
  currently a `pass` body), so the never-`HEALTHY` invariant of `_classify_error` is
  actually pinned (`AC-5`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `sqlite3` is imported in the module at `:640`, before the def, and `DbCondition` /
  `_classify_error` are imported from `db.recovery_classification` at `:11-14`; no
  import edit is needed.
- Attribute assignment `e.sqlite_errorcode = 5` on an `OperationalError` is allowed and
  `scripts/db/recovery_classification.py:44-46` reads it via
  `getattr(e, "sqlite_errorcode", None)`.
- The five mapping arms are already pinned by the def's neighbors (e.g.
  `test_classify_error_corruption_generic` at `:689`); the six samples cover each arm
  once without re-pinning the neighbors.

## Design decisions

- Implement rather than delete (the Plan's decision): no other pin asserts the
  never-`HEALTHY` invariant.
- Six samples, one per mapping arm: `sqlite3.DatabaseError("some corruption error")` →
  `CORRUPTION`; `sqlite3.OperationalError("database is locked")` with
  `sqlite_errorcode = 5` assigned → `LOCK_CONTENTION`;
  `OperationalError("attempt to write a readonly database")` → `PERMISSION_FAILURE`
  (text map at `recovery_classification.py:37`);
  `OperationalError("file is not a database")` → `INVALID_FORMAT`; `ValueError` and
  `RuntimeError` → `UNKNOWN`.
- The assertion is a set equality of the returned conditions against
  `{CORRUPTION, LOCK_CONTENTION, PERMISSION_FAILURE, INVALID_FORMAT, UNKNOWN}` plus
  absence checks that `DbCondition.HEALTHY` never appears (set level and per sample), so
  a new `HEALTHY` return arm fails the def.
- The body was validated green on a plan-time scratch copy and made to fail by flipping
  one mapping entry (`AC-7`).

## Alternatives considered

- Delete the def — rejected: the invariant would then have no pin at all.
- Re-pin the five arms individually here — rejected: the neighbors already pin them;
  the invariant def's job is the set-level and absence shape.

## Implementation

### Target file
`tests/db/test_db_recovery.py` (Modify)

### Procedure

1. Replace the `pass` body at `:685-686` with the six-sample construction: for each
   sample, build the exception (assigning `sqlite_errorcode = 5` for the
   `LOCK_CONTENTION` sample), call `_classify_error(e)`, and collect the results.
2. Assert the set equality against the five-condition set and the `HEALTHY` absence
   checks.

### Method

Pure test-side change: no production file is edited; the def keeps its name and docstring
and gains only the body.

### Details

`_classify_error` and `DbCondition` resolve from the module's existing imports at
`:11-14`; `sqlite3` resolves from the module-level import at `:640`. The def runs under
the module's existing selection (no marker change).

## Compatibility considerations

- No symbol, column, or shared constant is removed or renamed; the consumer scan is not
  triggered.
- The def's name is unchanged, so no baseline or allowlist entry moves.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/db/test_db_recovery.py` restores the def. The implementation
lands in the Phase 3 commit together with the other implementations and repairs
(`AC-13`).

## Validation plan

- `uv run pytest tests/db/test_db_recovery.py -q` → all defs pass (111 collected at the
  plan-time HEAD); the invariant def asserts the five-condition set.
- Mutation (`AC-7`): flip one mapping entry in `scripts/db/recovery_classification.py`
  on the working tree → the def fails; revert with
  `git checkout -- scripts/db/recovery_classification.py`.
- `uv run ruff check tests/db/test_db_recovery.py` and
  `uv run ruff format --check tests/db/test_db_recovery.py` → clean.

## Completion criteria

- `AC-5`: the def pins the never-`HEALTHY` invariant (set equality + absence checks).
- `AC-7`: the def fails under the named production mutation and passes after the revert.

## Out of Scope

- No other def in the module is touched.
- No production file is edited (the mutation run is a temporary local edit reverted
  before the commit).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-145644 | 20261225-145834 | Files: tests/db/test_db_recovery.py REQ-005 six-sample mapping implemented; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-145834 | 20261225-145834 | Module: 111 collected/111 passed; AC-7 mutation (errorcode map 5->UNKNOWN) failed the def, revert restored pass |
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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/db/test_db_recovery.py`
