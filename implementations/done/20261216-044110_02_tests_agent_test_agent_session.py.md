## Goal

- Give `tests/agent/test_agent_session.py` the guard test `test_shared_session_ddl_matches_production_schema` (new) (REQ-006, landing with the shared-module commit) and replace its `_SCHEMA_SQL` literal and `_FakeSQLiteHelper` definition with the shared resettable fake in the resettable-group commit (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:41-57`; `_write_lock = Lock()` is at `:60` with the `from threading import Lock` import at `:17`; the fake spans `:63-129` (auto-init `:79-83`, `reset()` `:87-88`, `def write_transaction(` at `:97`); the class-level reset call site is `:135`; manual `conn.executescript(_SCHEMA_SQL)` sites are `:144`, `:457`, `:584`, `:775`, `:808`; the `SESSION_TITLE_STORAGE_MAX_CHARS` import at `:24` is untouched by this document; the suite collects 68 tests.
- The shared names `session_ddl` (new), `SESSION_FIXTURE_DIMS`, and `ResettableFakeSQLiteHelper` are declared in the `tests/agent/_session_test_store.py` document (this Plan's shared-module row); this document consumes them.
- `Lock` is used nowhere else in the module, so deleting the fake and `_write_lock` makes the `:17` import unused; ruff F401 catches it if the deletion is missed.

## Design decisions

- Alias the shared class (`from tests.agent._session_test_store import ResettableFakeSQLiteHelper as _FakeSQLiteHelper`) so the 68 tests' constructor calls and the `:135` `reset()` call site stay byte-identical (REQ-004's behavior-lock, AC-3).
- Bind `_SCHEMA_SQL = session_ddl()` so the five manual executescript sites stay byte-identical (REQ-003's binding rule).
- Append the guard test as pure addition before any consolidation edit, so the unit-1 commit's diff against this file is additions only (AC-6, REQ-009).

## Alternatives considered

- Rewriting call sites to the new class names: rejected - AC-3 limits the diff to literal deletions, fake class statements, and import lines.
- Putting the guard test in a new test file: rejected - REQ-006 names `tests/agent/test_agent_session.py` as its home because the suite is the fixture's primary consumer (Plan row rationale).

## Implementation

### Target file
`tests/agent/test_agent_session.py`

### Procedure

1. Append `test_shared_session_ddl_matches_production_schema` (new) to the module: import `tests.agent._session_test_store` (`session_ddl` (new), `SESSION_FIXTURE_DIMS`) and `db.schema_sql.build_session_schema_sql`; assert `session_ddl() == build_session_schema_sql(SESSION_FIXTURE_DIMS, vector_enabled=False)`, that the result contains `strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`, and that it contains neither `datetime('now')` nor `vec0` (REQ-006, AC-1; lands in the shared-module commit, Plan Phase 2).
2. In the resettable-group commit (Plan Phase 4): delete the `_SCHEMA_SQL` literal (`:41-57`) and bind `_SCHEMA_SQL = session_ddl()`; delete `class _FakeSQLiteHelper` (`:63-129`) and `_write_lock` (`:60`) plus the now-unused `from threading import Lock` (`:17`); add the shared alias import for `ResettableFakeSQLiteHelper as _FakeSQLiteHelper` and `session_ddl` (new).
3. Run `uv run pytest tests/agent/test_agent_session.py -q` after each commit: baseline + 1 after step 1, baseline + 1 after step 2 (validation plan resettable row).

### Method

- Two commits touch this file: an append-only guard-test addition (unit 1) and the group-consolidation replacement (unit 2); no assertion, patch string, or side_effect line changes (AC-3, AC-6).

### Details

- `reset()` call sites (fixture at `:135`) resolve through the alias unchanged; the shared `reset()` clears the class-level `_initialized_conns` set exactly as the deleted `:87-88` did (Plan Assumptions).
- `write_transaction` use sites inside tests are unchanged; the contextmanager now arrives via the shared resettable shape (REQ-002).
- The fixture DDL gains the production tables (`session_diagnostics`, episodic, fts5) and the `strftime` default; verification found no table-count or timestamp-format assertion in this suite (Plan Design decision 2, REQ-007).

## Compatibility considerations

- The suite count moves from 68 to 69 exactly once (the guard), matching AC-7's `tests/agent` baseline + 1.
- This row is one of the files the `sessrev003` and `sessrev004` Plans rewrite next; they declare `Depends on` bullets on this Plan (Plan Assumptions), so their later edits see the consolidated shape this document lands.

## Security considerations

- Test-only change; the guard test actively protects against schema drift (REQ-006).

## Rollback considerations

- The guard-test append reverts with the unit-1 commit. The consolidation part reverts with the resettable group commit, restoring the local literal and fake exactly as captured in Assumptions.

## Validation plan

- `uv run pytest tests/agent/test_agent_session.py -q -k shared_session_ddl_matches_production_schema` passes (AC-1).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_agent_session.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_agent_session.py` report no match after step 2 (AC-2, AC-3).
- `rg -n "datetime('now')" tests/agent/test_agent_session.py` reports no match (AC-2).
- Suite stays at step-1 baseline + 1 with no changed assertion (AC-5).

## Completion criteria

- The file contains the guard test, the `_SCHEMA_SQL = session_ddl()` binding, and the shared-fake alias import, and no local DDL text, fake class, or lock (REQ-003, REQ-004, REQ-006; AC-1 to AC-3).

## Out of Scope

- the shared module itself (its own document), the other resettable-group modules (their documents), and the `SESSION_TITLE_STORAGE_MAX_CHARS` import at `:24`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the guard test landing with the shared-module commit | Completed | — | 2026-12-16 | guard test appended; suite 69=68+1; commit b10c63c30 |
| 2 | Replace the literal, fake, and lock with shared imports in the resettable-group commit | Completed | — | 2026-12-16 | REQ-003, REQ-004 |
| 3 | Run the suite at baseline + 1 and the module-scoped greps | Completed | — | 2026-12-16 | 82 passed (69/7/6); orchestrator 147; commit b73bf13aa |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-006
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_agent_session.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: `_SCHEMA_SQL` `:41-57`, `_write_lock` `:60`, fake `:63-129`, `:135` reset site and the five manual executescript sites all matched byte-for-byte; suite baseline re-measured at 68.
- Step 1 landed in commit b10c63c30 (guard test appended, suite 68 to 69 = AC-7 tests/agent baseline + 1). Step 2 landed in commit b73bf13aa: literal, `_write_lock`, fake, and the now-unused `from threading import Lock` and `from contextlib import contextmanager` imports deleted; `_SCHEMA_SQL = session_ddl()` and the `ResettableFakeSQLiteHelper as _FakeSQLiteHelper` alias added; `:135` `reset()` and all executescript sites byte-identical.
- Gates: suite 69 passed after each commit; `rg "CREATE TABLE IF NOT EXISTS sessions"` and `rg "class _FakeSQLiteHelper"` 0 matches; the guard assertion is the file's only `datetime('now')` occurrence (an assertion, not DDL); included in the all-Pass full gate run.
