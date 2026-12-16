## Goal

- Replace `tests/agent/test_history_compression_consistency.py`'s `_SCHEMA_SQL` literal and core-shape `_FakeSQLiteHelper` with the shared core imports (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:42-58`; the fake spans `:61-103` and is the core-shape source the shared-module document copies bodies from (`open`, `execute` without auto-init, `executemany`, `fetchall`, `commit`, `close`, `begin_immediate`, `__enter__`/`__exit__`); manual executescript sites are `:109` and `:122`; the suite collects 18 tests.
- The shared core class adds auto-init and `reset()` this module's fake never had: both are inert here because every fixture already runs `executescript` before any `execute`, and statements are `CREATE TABLE IF NOT EXISTS` (Plan Assumptions).

## Design decisions

- The shared core body is this module's body plus the auto-init/reset blocks, so after consolidation the file's fake and the shared class are the same shape; the local deletion is a pure duplication removal (REQ-004).

## Alternatives considered

- Leaving this module's fake local because it lacks auto-init today: rejected - the Plan's enumeration assigns it to the core shape and the additions are inert (REQ-002).

## Implementation

### Target file
`tests/agent/test_history_compression_consistency.py`

### Procedure

1. In the core-group commit (Plan Phase 3): delete the `_SCHEMA_SQL` literal (`:42-58`) and `class _FakeSQLiteHelper` (`:61-103`); add `_SCHEMA_SQL = session_ddl()` and the `FakeSQLiteHelper as _FakeSQLiteHelper` alias import.
2. Run `uv run pytest tests/agent/test_history_compression_consistency.py -q` at its baseline count immediately after the conversion (Plan step 3).

### Method

- One commit; literal and fake deleted, shared imports bound, 18 behavior-locked tests unchanged.

### Details

- The fake body deleted here is the very body copied into the shared core class in the shared-module document; the diff for this file is deletion plus imports only (AC-3).
- Fixture executescript sites `:109` and `:122` keep the bound `_SCHEMA_SQL` name unchanged.

## Compatibility considerations

- No importer outside this module references its private names (Plan Consumer scan).

## Security considerations

- Test-only change; compression-consistency assertions unchanged.

## Rollback considerations

- Reverts with the core-group commit (Plan Release unit 2).

## Validation plan

- `uv run pytest tests/agent/test_history_compression_consistency.py -q` at step-1 baseline (AC-5).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_history_compression_consistency.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_history_compression_consistency.py` report no match (AC-2, AC-3).

## Completion criteria

- The file imports the shared core fake and binds `session_ddl()`, with no local DDL text or fake (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- the shared class bodies (their document) and rag/db-domain schema copies (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the literal and fake with shared core imports | Completed | — | 2026-12-16 | REQ-003, REQ-004 |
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
- **Related target files**: `tests/agent/test_history_compression_consistency.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: literal `:42-58` and fake `:61-103` matched byte-for-byte; this fake is the shared core body source (its `commit` is the unguarded variant - finding 1 of the shared-module document); suite baseline 18.
- Landed in commit debafe837 (Phase 3): literal replaced by `_SCHEMA_SQL = session_ddl()`, fake deleted, `FakeSQLiteHelper as _FakeSQLiteHelper` alias added, and the newly unused `from contextlib import contextmanager` import deleted; the two fixture executescript sites unchanged.
- Gates: 18 passed; `rg "CREATE TABLE IF NOT EXISTS sessions"` and `rg "class _FakeSQLiteHelper"` 0 matches (the fake gains auto-init and the core `begin_immediate` through the shared shape - inert additions under the Plan Assumptions); all-Pass full gate run.
