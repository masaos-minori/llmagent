## Goal

- Repoint `tests/agent/services/test_session_title.py`'s sibling import at `:19` from `tests.agent.test_session_restore` to the shared fixture module (REQ-005).

## Scope

**Release unit**: private-import removal

## Assumptions

- Verified at HEAD 146f02001: `:19` is `from tests.agent.test_session_restore import _SCHEMA_SQL, _FakeSQLiteHelper`; the module uses `_SCHEMA_SQL` at `:155` (executescript) and `_FakeSQLiteHelper` at `:157-158` (factory signature and construction); the file collects 12 tests (the services-suite baseline recorded in the Plan is 775).
- Phase 3 already converted `tests/agent/test_session_restore.py` to a shared-name binding, so the old import path resolves today; this document cuts the dependency itself.

## Design decisions

- Import the shared names directly and keep the local spellings: `session_ddl` bound as `_SCHEMA_SQL = session_ddl()` plus `FakeSQLiteHelper as _FakeSQLiteHelper`, so `:155-158` stay byte-identical (AC-3, AC-4).

## Alternatives considered

- Re-exporting the shared names through `tests.agent.test_session_restore`: rejected - that preserves the coupling AC-4 removes (Plan Design decision 1).

## Implementation

### Target file
`tests/agent/services/test_session_title.py`

### Procedure

1. In the private-import-removal commit (Plan Phase 6): replace the `:19` import with the shared-module imports (`session_ddl` binding plus the `FakeSQLiteHelper` alias).
2. Run `uv run pytest tests/agent/services/test_session_title.py -q` at its baseline (Plan step 6).

### Method

- One import line replaced by the shared binding and alias; nothing else in the file changes.

### Details

- The `# noqa: ARG001` factory comment at `:157` stays untouched (AC-3).

## Compatibility considerations

- The `tests/agent/services` suite stays at its step-1 baseline (AC-5).

## Security considerations

- Test-only change.

## Rollback considerations

- Reverting the private-import-removal commit restores the old sibling imports in all three importer files together (Plan Release unit 3).

## Validation plan

- `rg -n "from tests.agent.test_session_restore import" tests/agent/services/test_session_title.py` reports no match (AC-4).
- `uv run pytest tests/agent/services/test_session_title.py -q` at its baseline (AC-5).

## Completion criteria

- The file imports its fixture names only from `tests.agent._session_test_store` (REQ-005; AC-4, AC-5).

## Out of Scope

- the sibling importer's own edits (`tests/agent/services/test_session_transition.py` document) and non-session private imports (Plan Out-of-Scope, `UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the sibling import with shared-fixture imports | Completed | — | 2026-12-16 | REQ-005 |
| 2 | Run the suite at its baseline and the AC-4 grep | Completed | — | 2026-12-16 | AC-4, AC-5 |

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
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/services/test_session_title.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: `:19` sibling import and the `:155`/`:157-158` use sites matched byte-for-byte; suite baseline 12.
- Landed in commit 9b68728d8 (Phase 6): `:19` replaced by the shared `FakeSQLiteHelper as _FakeSQLiteHelper, session_ddl` import plus the `_SCHEMA_SQL = session_ddl()` binding; `:155-158` byte-identical (AC-3, AC-4).
- Gates: 12 passed; AC-4 grep `from tests.agent.test_session_restore import` 0 matches tree-wide; all-Pass full gate run.
