## Goal

- Replace `tests/agent/test_regression_diagnostic_persist.py`'s three DDL literals (the module-level `_SCHEMA` and the two inline `_SESSIONS_SCHEMA` blocks) and its minimal fake with the shared core imports (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: the module-level `_SCHEMA = """` spans `:22-43` (a `session_diagnostics` table with the production `strftime` default plus a `messages` copy with the drifted `datetime('now')` default); the fixture executescript runs `:75`; the minimal fake spans `:46-69` (`open` carries a `**_: object` catch-all; no `executemany`, `close`, or `begin_immediate`); the two inline `_SESSIONS_SCHEMA` literals span `:161-167` (executescript `:168`) and `:190-196` (executescript `:197`); the suite collects 6 tests.
- The `_SCHEMA` copy was not enumerated in the Issue's Background; the re-verified Plan (Background bullet 2, REQ-003 list, row evidence) counts it as the twelfth drifted literal and brings it into scope.
- REQ-002's recorded addition applies here: `executemany`, `close`, and `begin_immediate` arrive with the shared core class; the `open` signature loses only the `**_` catch-all (shared-module document records the exception path if any call site needs it).

## Design decisions

- All three literals collapse into one `_SCHEMA_SQL = session_ddl()` binding: the fixture DDL contains `sessions`, `messages`, and `session_diagnostics` (Plan Design decision 2), so the diagnostics assertions keep working against the production-shaped table.
- The inline blocks become plain `fake_db._conn.executescript(_SCHEMA_SQL)` calls (or drop entirely if redundant with the fixture binding); choosing the retained-call form keeps the diff minimal (AC-3).

## Alternatives considered

- Leaving `_SCHEMA` in place because it also models `session_diagnostics`: rejected - the production template ships `session_diagnostics`, and REQ-003's module-level rule forbids keeping any DDL literal in the ten modules.

## Implementation

### Target file
`tests/agent/test_regression_diagnostic_persist.py`

### Procedure

1. In the core-group commit (Plan Phase 3): delete `_SCHEMA` (`:22-43`) and bind `_SCHEMA_SQL = session_ddl()`; run the fixture executescript (`:75`) from the binding; delete the two inline `_SESSIONS_SCHEMA` literals (`:161-167`, `:190-196`) and call `fake_db._conn.executescript(_SCHEMA_SQL)` at their sites; delete `class _FakeSQLiteHelper` (`:46-69`) and add the shared core alias import.
2. Run `uv run pytest tests/agent/test_regression_diagnostic_persist.py -q` at its baseline (Plan step 3); record the recorded additions in the commit message (REQ-002).

### Method

- One commit; three literal deletions, one binding, fake replaced by the shared import; 6 behavior-locked tests unchanged.

### Details

- The two tests this file pins assert `save_diagnostic()` writes only `session_diagnostics` and never touches `messages`; both read counts, not defaults, so the `strftime` switch is invisible (REQ-007).
- `_SCHEMA`'s `idx_diag_session` index name disappears with the literal; the production template carries its own diagnostics indexes (no test names the old index).

## Compatibility considerations

- Suite count stays 6 (AC-5); the fake's `**_` catch-all removal is the only signature narrowing in the ten-module batch (Assumptions).

## Security considerations

- Test-only change.

## Rollback considerations

- Reverts with the core-group commit (Plan Release unit 2), restoring all three literals verbatim.

## Validation plan

- `uv run pytest tests/agent/test_regression_diagnostic_persist.py -q` at step-1 baseline (AC-5).
- `rg -n "datetime('now')" tests/agent/test_regression_diagnostic_persist.py` reports no match (AC-2).
- `rg -n "class _FakeSQLiteHelper" tests/agent/test_regression_diagnostic_persist.py` reports no match (AC-3).

## Completion criteria

- The file binds `session_ddl()` for all its schema needs and imports the shared core fake, with no DDL literal left anywhere in it (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- the shared class bodies (their document) and rag-domain DDL copies (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the three literals and the minimal fake with shared core imports | Completed | — | 2026-12-16 | REQ-003, REQ-004 |
| 2 | Run the suite at its baseline and record the recorded additions in the commit message | Completed | — | 2026-12-16 | REQ-002, AC-5 |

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
- **Related target files**: `tests/agent/test_regression_diagnostic_persist.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: `_SCHEMA` `:22-43` (already `strftime` for diagnostics, `datetime('now')` for messages), fake `:46-69` (its `open` carries a `**_: object` catch-all; no call site passed extra kwargs - REQ-002's keep-local exception was not triggered), inline `_SESSIONS_SCHEMA` blocks at `:161-167`/`:190-196` all matched; suite baseline 6.
- Landed in commit debafe837 (Phase 3): `_SCHEMA` replaced by `_SCHEMA_SQL = session_ddl()`, the fixture executescript repointed, the two inline literals deleted in favor of `fake_db._conn.executescript(_SCHEMA_SQL)` - the shared sessions table is a strict superset of the inline minimal one (adds `undo_floor_message_id`), observable as no change at baseline - and the fake deleted for the core alias.
- Gates: 6 passed; greps 0 matches; all-Pass full gate run.
