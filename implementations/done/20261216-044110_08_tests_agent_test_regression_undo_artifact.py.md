## Goal

- Replace `tests/agent/test_regression_undo_artifact.py`'s `_SCHEMA_SQL` literal, `_write_lock`, and resettable-shape `_FakeSQLiteHelper` with the shared resettable imports (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:32-48`; `_write_lock = Lock()` is at `:51` with `from threading import Lock` at `:16`; the fake spans `:54-118` (auto-init executescript at `:71`, lock uses inside the fake at `:69`, `:89`, `:95`); the class-level reset call site is `:123` and the fixture executescript is `:131`; the suite collects 6 tests.
- Byte-identical fake pair with `tests/agent/test_undo_db_memory_parity.py` (the only such pair in the tree), so the shared-module resettable body is copied from this exact shape and both files import it.

## Design decisions

- Same alias recipe as `tests/agent/test_undo_db_memory_parity.py`: shared resettable alias plus `_SCHEMA_SQL = session_ddl()`; the `:123` `reset()` site unchanged (AC-3).

## Alternatives considered

- Keeping the local `_write_lock`: rejected for the same reason as its pair file - the init set it guards now lives in the shared class.

## Implementation

### Target file
`tests/agent/test_regression_undo_artifact.py`

### Procedure

1. In the resettable-group commit (Plan Phase 4): delete the `_SCHEMA_SQL` literal (`:32-48`), `_write_lock` (`:51`), and `class _FakeSQLiteHelper` (`:54-118`); drop the unused `from threading import Lock` (`:16`); add `_SCHEMA_SQL = session_ddl()` and the shared resettable alias import.
2. Run `uv run pytest tests/agent/test_regression_undo_artifact.py -q` at its baseline (Plan step 4).

### Method

- One commit; definition deletions plus import bindings; 6 behavior-locked tests unchanged.

### Details

- The artifact regression asserts on DB contents after undo; switching the timestamp default does not touch those assertions (REQ-007 verification sample).

## Compatibility considerations

- Suite count stays 6 (AC-5).

## Security considerations

- Test-only change.

## Rollback considerations

- Reverts with the resettable-group commit (Plan Release unit 2).

## Validation plan

- `uv run pytest tests/agent/test_regression_undo_artifact.py -q` at step-1 baseline (AC-5).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_regression_undo_artifact.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_regression_undo_artifact.py` report no match (AC-2, AC-3).

## Completion criteria

- The file imports the shared resettable fake and binds `session_ddl()`, with no local DDL text, fake, or lock (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- the shared class bodies (their document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the literal, lock, and fake with shared resettable imports | Completed | — | 2026-12-16 | REQ-003, REQ-004 |
| 2 | Run the suite at its baseline count | Completed | — | 2026-12-16 | AC-5 |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_regression_undo_artifact.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: literal `:32-48`, `_write_lock` `:51`, fake `:54-118`, `:123` reset site matched byte-for-byte; diff against the parity file's fake confirmed empty; suite baseline 6.
- Landed in commit b73bf13aa (Phase 4): literal, `_write_lock`, fake, and the unused `Lock`/`contextmanager` imports replaced by the shared binding and resettable alias; `:123` reset site unchanged.
- Gates: 6 passed (82 with the group); greps 0 matches; all-Pass full gate run.
