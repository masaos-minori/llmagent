## Goal

- Replace `tests/agent/test_undo_db_memory_parity.py`'s `_SCHEMA_SQL` literal, `_write_lock`, and resettable-shape `_FakeSQLiteHelper` with the shared resettable imports (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:30-46`; `_write_lock = Lock()` is at `:48` with `from threading import Lock` at `:19`; the fake spans `:51-115` (its auto-init runs `executescript(_SCHEMA_SQL)` at `:68`, lock uses inside the fake at `:66`, `:86`, `:92`); the class-level reset call site is `:127` and the fixture executescript is `:135`; the suite collects 7 tests.
- The fake is byte-identical to `tests/agent/test_regression_undo_artifact.py`'s (Plan row rationale), so the same alias recipe applies to both files.
- `Lock` has no use outside the fake body; after the replacement the `:19` import is unused.

## Design decisions

- Same alias strategy as the resettable group: `ResettableFakeSQLiteHelper as _FakeSQLiteHelper` keeps the `:127` `reset()` call site and the memory-parity assertions byte-identical (AC-3).
- `_SCHEMA_SQL = session_ddl()` keeps the `:135` fixture executescript unchanged (REQ-003).

## Alternatives considered

- Keeping the local `_write_lock` as a module-local copy: rejected - the lock exists to guard the shared init set, which now lives in the shared class; a second lock would race it (Plan step 4/5 notes).

## Implementation

### Target file
`tests/agent/test_undo_db_memory_parity.py`

### Procedure

1. In the resettable-group commit (Plan Phase 4): delete the `_SCHEMA_SQL` literal (`:30-46`), `_write_lock` (`:48`), and `class _FakeSQLiteHelper` (`:51-115`); drop the unused `from threading import Lock` (`:19`); add `_SCHEMA_SQL = session_ddl()` and the shared alias import.
2. Run `uv run pytest tests/agent/test_undo_db_memory_parity.py -q` at its baseline count immediately after the conversion (Plan step 4).

### Method

- One commit, definition deletions plus import bindings; the 7 behavior-locked parity tests unchanged.

### Details

- The fake's lock-protected auto-init moves into the shared class; this file's only remaining schema use is the `:135` executescript through the bound name.
- The memory-parity pairing with `tests/agent/test_regression_undo_artifact.py` survives because both files import the same shared class.

## Compatibility considerations

- The suite touches memory-domain tables (`episodic_events`) through the fixture DDL, which the production template already ships (Plan Design decision 2 superset note).

## Security considerations

- Test-only change with unchanged parity assertions.

## Rollback considerations

- Reverts with the resettable-group commit (Plan Release unit 2), restoring the byte-identical fake pair.

## Validation plan

- `uv run pytest tests/agent/test_undo_db_memory_parity.py -q` at step-1 baseline, all pass (AC-5).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_undo_db_memory_parity.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_undo_db_memory_parity.py` report no match (AC-2, AC-3).

## Completion criteria

- The file imports the shared resettable fake and binds `session_ddl()`, with no local DDL text, fake, or lock (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- `tests/agent/memory/` domain fixtures (Plan Out-of-Scope) and the shared class definitions.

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
- **Related target files**: `tests/agent/test_undo_db_memory_parity.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: literal `:30-46`, `_write_lock` `:48`, fake `:51-115`, `:127` reset site, `:135` executescript matched byte-for-byte; the parity-artifact fake pair diffed byte-identical as the Plan claimed; suite baseline 7.
- Landed in commit b73bf13aa (Phase 4): literal, `_write_lock`, fake, and the unused `from threading import Lock` / `from contextlib import contextmanager` imports replaced by `_SCHEMA_SQL = session_ddl()` and the resettable alias; `:127` reset site and fixture unchanged.
- Gates: 7 passed (82 with the resettable group); `rg "class _FakeSQLiteHelper"` 0 matches; all-Pass full gate run.
