## Goal

- Replace `tests/agent/test_session_message_repo.py`'s `_SCHEMA_SQL` literal and `_guard`-style `_FakeSQLiteHelper` with the shared fault-injecting imports (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:28-42`; the fake spans `:45-103` (`_state` init in `__init__`, `_guard` with message `injected session-repo failure` raising at `:60`; no auto-init, no `_initialized_conns`); fixture executescript sites include `:125`, `:247`, `:334`, `:526`, `:587`, `:632`, `:667`, `:687`, `:706`, `:774`; the suite collects 79 tests.
- The injected-failure message changes from `injected session-repo failure` to the shared class's `injected turn-persistence failure` string: wording only - the module's assertions target exception types and DB state, and `test_all_invalid_roles_returns_without_write` asserts no DB connection opens, not text (Plan shared-module document, message choice).
- The shared fault shape inherits auto-init this fake lacked: inert because the fixtures already run `executescript(_SCHEMA_SQL)` before use and the shared init is `IF NOT EXISTS` DDL (Plan Assumptions).

## Design decisions

- Alias `FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper`; `_make(target, db_config)` factories and `fake._state` installs stay byte-identical (AC-3).
- `_SCHEMA_SQL = session_ddl()` keeps the ten fixture executescript sites unchanged (REQ-003).

## Alternatives considered

- A second fault subclass to preserve the module's guard message: rejected - nothing asserts the message, and a per-module subclass recreates the duplication (shared-module document alternatives).

## Implementation

### Target file
`tests/agent/test_session_message_repo.py`

### Procedure

1. In the fault-injecting-group commit (Plan Phase 5): delete the `_SCHEMA_SQL` literal (`:28-42`) and bind `_SCHEMA_SQL = session_ddl()`; delete `class _FakeSQLiteHelper` (`:45-103`); add the shared fault-injecting alias import.
2. Run `uv run pytest tests/agent/test_session_message_repo.py -q` at its baseline together with `tests/agent/test_turn_persistence.py` (Plan step 5), confirming `test_all_invalid_roles_returns_without_write` (`:1014-1018`) unchanged.

### Method

- One commit; literal and fake deleted, shared imports bound, 79 behavior-locked tests unchanged.

### Details

- The `created_at` tests this row pins (`test_capture_returns_rows_with_message_id_and_created_at` `:851-866`, `test_restore_preserves_original_created_at` `:934-949` injecting `'2000-01-01T00:00:00Z'`) are format-independent by construction (REQ-007 verification).
- FK cascade is now present in the fixture DDL; this suite never enabled `PRAGMA foreign_keys`, so no cascade behavior existed or exists (no observable change).

## Compatibility considerations

- Suite count stays 79 (AC-5); no importer reads this module's private names (Plan Consumer scan).

## Security considerations

- Atomicity/error-path tests keep injecting exactly one `sqlite3.DatabaseError` per armed state.

## Rollback considerations

- Reverts with the fault-injecting group commit (Plan Release unit 2).

## Validation plan

- `uv run pytest tests/agent/test_session_message_repo.py -q` at step-1 baseline, all pass (AC-5).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_session_message_repo.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_session_message_repo.py` report no match (AC-2, AC-3).

## Completion criteria

- The file imports the shared fault-injecting fake and binds `session_ddl()`, with no local DDL text or fake (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- `begin_immediate` fidelity comparisons against `scripts/db/helper.py` (`UNK-04`) and the shared class definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the literal and fake with shared fault-injecting imports | Pending | — | — | REQ-003, REQ-004 |
| 2 | Run the fault-group suites at baselines | Pending | — | — | AC-5; Plan step 5 |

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
- **Related target files**: `tests/agent/test_session_message_repo.py`
