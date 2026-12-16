## Goal

- Pin the moved statements at their new location with the eight planned owner-level tests: test_create_session_returns_lastrowid, test_create_session_raises_schema_missing_error, test_create_session_maps_sqlite_error_to_schema_missing_error, test_create_session_propagates_unrelated_operational_error, test_set_title_truncates_at_storage_cap, test_list_sessions_returns_raw_joined_rows, test_delete_session_returns_true_and_cascades, test_delete_session_returns_false_when_not_found (new), written against the sessrev013 shared fixture (REQ-005).

## Scope

**Release unit**: owner-level tests, docs, gates

## Assumptions

- The fixture module tests/agent/_session_test_store.py exists only after the sessrev013 procedure (pass 20261216-044110_01) lands - the Plan's `Depends on` bullet 1 exists for this file's consumption of it.
- The schema-missing tests use fakes from the shared fixture: a fake DB whose sqlite_master lookup returns no row, and an injected sqlite3.OperationalError carrying sqlite_errorcode == 1 (the sess002 fallback path re-pinned at the owner level).
- The truncation test stores a 33-char title and asserts the stored row is 32 chars (AC-5).
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Owner-level pinning closes the validation-quality gap (Plan Validation quality baseline): today the statements are covered only through facade mock patches and the fallback branch only through facade schema-missing tests.
- The final test count may grow at implementation but never drops below 8 (REQ-005, UNK-04); the completion report records it.

## Alternatives considered

- Skip new tests and rely on the repointed facade suites: rejected - Issue Testing Expectations bullet 2 requires owner-level pinning at the new location.

## Implementation

### Target file
`tests/agent/test_session_store_repo.py` (new)

### Procedure

1. In commit 2 (Plan phase 5): create the file with the eight tests against the shared fixture; run `uv run pytest tests/agent/test_session_store_repo.py -q`.

### Method

- New test file; no edits to existing tests.

### Details

- list_sessions raw-row test asserts order, LIMIT, and message_count from the LEFT JOIN with no is_current key (REQ-001); the unrelated-OperationalError test asserts the error propagates unchanged (verbatim fallback semantics).

## Compatibility considerations

- This file's own patches target agent.session_store_repo.SQLiteHelper from creation - it is not part of the 26-site repoint census (AC-4 counts it on the new target).

## Security considerations

- Test addition only.

## Rollback considerations

- Commit 2 reverts alone; commit 1 remains green without it.

## Validation plan

- `uv run pytest tests/agent/test_session_store_repo.py -q`: at least 8 collected, all pass (AC-5).

## Completion criteria

- The four statements and the fallback have owner-level coverage independent of the facade (REQ-005; AC-5).

## Out of Scope

- facade identity behavior (already covered by test_agent_session.py) and the message-repo statements.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the eight owner-level tests in commit 2 | Completed | — | 2026-12-17 | REQ-005; commit 2; Plan step 5; Gated: plans/done/20261215-180605_sessrev013_build-session-test-schemas.md phase 2 - the shared fixture module it consumes must exist |
| 2 | Run the new module at 8+ collected | Completed | — | 2026-12-17 | AC-5; UNK-04 |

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
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `tests/agent/test_session_store_repo.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: the sessrev013 shared fixture landed as the Assumptions expected - `tests/agent/_session_test_store.py` exports `session_ddl()` and `FakeSQLiteHelper`/`ResettableFakeSQLiteHelper`/`FaultInjectingFakeSQLiteHelper` (the Plan's `_SCHEMA_SQL`/`_FakeSQLiteHelper` wording maps to `session_ddl()`/`FakeSQLiteHelper`); sqlite3 exception attributes probed at runtime: `sqlite_errorcode`/`sqlite_errorname` are writable on handmade `OperationalError` instances, real missing-table errors carry code 1 / `SQLITE_ERROR`, and `session_ddl()` is idempotent.
- Executed in commit d77a0953e: the eight planned tests landed exactly as named (grouped in `TestCreateSession`/`TestSetTitle`/`TestListSessions`/`TestDeleteSession`) against a real-schema in-memory connection behind `FakeSQLiteHelper` patched via `agent.session_store_repo.SQLiteHelper`; three fakes cover the failure trio: no-schema-init (`_NoInitFakeSQLiteHelper`), pre-flight race with the code 1 / name / message trio (`_VanishedTableFakeSQLiteHelper`), and a non-SQLITE_ERROR `OperationalError` propagating unchanged (`_BrokenDiskFakeSQLiteHelper`). UNK-04 outcome: final test count 8 (AC-5).
- Gates in the commit: 8 collected, 8 passed; ruff/format/mypy green; the file's only patch target is the new module from creation, so its single `SQLiteHelper` mention is counted on the new target, not in the 26-mention repoint census (AC-4). Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
