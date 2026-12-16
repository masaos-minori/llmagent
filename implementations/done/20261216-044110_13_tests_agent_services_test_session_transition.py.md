## Goal

- Repoint `tests/agent/services/test_session_transition.py`'s sibling import at `:28` from `tests.agent.test_session_restore` to the shared fixture module (REQ-005).

## Scope

**Release unit**: private-import removal

## Assumptions

- Verified at HEAD 146f02001: `:28` is `from tests.agent.test_session_restore import _SCHEMA_SQL, _FakeSQLiteHelper`; the module uses `_SCHEMA_SQL` at `:41` (executescript) and `_FakeSQLiteHelper` at `:54-55` (factory signature and construction); the file collects 19 tests (the services-suite baseline recorded in the Plan is 775).

## Design decisions

- Same binding/alias recipe as `tests/agent/services/test_session_title.py`: shared imports, local spellings kept, use sites byte-identical (AC-3, AC-4).

## Alternatives considered

- Re-exporting through the sibling test module: rejected for the same reason as the title document.

## Implementation

### Target file
`tests/agent/services/test_session_transition.py`

### Procedure

1. In the private-import-removal commit (Plan Phase 6): replace the `:28` import with the shared-module imports (`session_ddl` binding plus the `FakeSQLiteHelper` alias).
2. Run `uv run pytest tests/agent/services/test_session_transition.py -q` at its baseline (Plan step 6).

### Method

- One import line replaced; nothing else changes.

### Details

- The `# noqa: ARG001` factory comment at `:54` stays untouched (AC-3).

## Compatibility considerations

- The `tests/agent/services` suite stays at its step-1 baseline (AC-5).

## Security considerations

- Test-only change.

## Rollback considerations

- Reverts with the private-import-removal commit alongside the other importers.

## Validation plan

- `rg -n "from tests.agent.test_session_restore import" tests/agent/services/test_session_transition.py` reports no match (AC-4).
- `uv run pytest tests/agent/services/test_session_transition.py -q` at its baseline (AC-5).

## Completion criteria

- The file imports its fixture names only from `tests.agent._session_test_store` (REQ-005; AC-4, AC-5).

## Out of Scope

- the other importer documents and non-session private imports (`UNK-03`).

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
- **Related target files**: `tests/agent/services/test_session_transition.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: `:28` sibling import and the executescript/`_make` use sites matched byte-for-byte; suite baseline 19.
- Landed in commit 9b68728d8 (Phase 6): `:28` replaced by the shared core imports plus `_SCHEMA_SQL = session_ddl()`; every use site byte-identical.
- Gates: 19 passed; AC-4 grep 0 matches; all-Pass full gate run.
