## Goal

- Replace `tests/agent/test_session_restore.py`'s `_SCHEMA_SQL` literal and core-shape `_FakeSQLiteHelper` with the shared core imports, ending the file's role as the fixture source the two service importers read today (REQ-003 to REQ-005).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:609-625`; the fake spans `:628-659` (`open`, `execute`, `executemany`, `fetchall`, `commit`, `close`, `__enter__`/`__exit__`; no `begin_immediate`, no auto-init); the fixture executescript is `:670`; patch sites use `side_effect=_make`, not private names; the suite collects 31 tests.
- `tests/agent/services/test_session_title.py:19` and `tests/agent/services/test_session_transition.py:28` import `_SCHEMA_SQL, _FakeSQLiteHelper` from this module until Phase 6; both names must stay importable through the consolidation commit via the binding and alias.
- The shared core adds `begin_immediate`, auto-init, and `reset()` this fake lacked; all inert under the Plan Assumptions (same `IF NOT EXISTS` DDL, uncalled on this suite's paths).

## Design decisions

- Keep the local names via `_SCHEMA_SQL = session_ddl()` and the `FakeSQLiteHelper as _FakeSQLiteHelper` alias so the two service importers keep collecting until Phase 6 repoints them (Plan step 5/6 ordering, mirroring the orchestrator bridge in `tests/agent/test_turn_persistence.py` - here no `# noqa` is needed because both names stay in use within this module).

## Alternatives considered

- Repointing the service importers in this commit: rejected - REQ-009 puts the private-import removals in their own commit so a revert of the import removal restores the sibling imports cleanly (Plan Release unit 3).

## Implementation

### Target file
`tests/agent/test_session_restore.py`

### Procedure

1. In the core-group commit (Plan Phase 3): delete the `_SCHEMA_SQL` literal (`:609-625`) and bind `_SCHEMA_SQL = session_ddl()`; delete `class _FakeSQLiteHelper` (`:628-659`); add the shared core alias import.
2. Run `uv run pytest tests/agent/test_session_restore.py -q` at its baseline count (Plan step 3).
3. Confirm the service suites still collect and pass at this boundary (they import the retained names); Phase 6 (importer documents) completes their repointing (REQ-005, AC-4).

### Method

- One commit for this document; the importer repointing is recorded in the two service documents.

### Details

- `:670` executescript keeps the bound name; patch sites use `side_effect=_make` factories unchanged (AC-3).
- After this row lands, this module is no longer the fixture source: the importers' repointing is what empties the coupling (Plan row rationale, AC-4 grep).

## Compatibility considerations

- The services domain stays green across the phase boundary (validation plan Importers row).

## Security considerations

- Test-only change; restore-behavior assertions unchanged.

## Rollback considerations

- The group commit reverts with the core group (Plan Release unit 2); because the local names survive via the alias, the service suites stay green in both states.

## Validation plan

- `uv run pytest tests/agent/test_session_restore.py -q` at step-1 baseline (AC-5).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_session_restore.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_session_restore.py` report no match (AC-2, AC-3).
- `uv run pytest tests/agent/services -q` green at this boundary (Plan validation Importers row).

## Completion criteria

- The file binds the shared fixture names, contains no DDL text or fake class, and the service importers remain green until Phase 6 (REQ-003 to REQ-005; AC-2 to AC-5).

## Out of Scope

- the importers' own edits (their documents) and `tests/agent/test_session_memory_boundary.py`'s extended fake (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the literal and fake with shared core imports keeping local names for the importers | Completed | — | 2026-12-16 | REQ-003, REQ-004; bridge to Phase 6 |
| 2 | Run the suite and the services suites at baselines | Completed | — | 2026-12-16 | 130 passed (18/31/63/12/6); services 31 passed; commit debafe837 |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-005
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_session_restore.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: literal `:609-625` and fake `:628-659` matched byte-for-byte; the two service importers' private-name imports (`test_session_title.py:19`, `test_session_transition.py:28`) confirmed; suite baseline 31.
- Landed in commit debafe837 (Phase 3): literal and fake replaced by the `_SCHEMA_SQL = session_ddl()` binding and the core alias; `_SCHEMA_SQL` and `_FakeSQLiteHelper` stayed importable so the service suites kept passing at this boundary (12 + 19 passed).
- The importers themselves repointed in commit 9b68728d8 (Phase 6); after that no module imports fixture names from this file (AC-4 grep clear tree-wide). Gates: 31 passed at each boundary; all-Pass full gate run.
