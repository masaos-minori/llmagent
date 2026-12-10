## Goal

- `REQ-004` (pin the behavior): add per-domain tests that fail without the content-based existing-database rule of the procedure for `scripts/db/create_schema.py` and pass with it: a foreign-only file and a view-only file are refused without adding a schema object, an empty file and a missing path are initialized, and a name that only looks internal still counts as existing.
- `REQ-001` (any existing object marks an existing database) and `REQ-002` (fresh files stay fresh) are the behaviors asserted; `REQ-003` (nothing else changes) is guarded by leaving every existing test and assertion untouched.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: new tests and two new helpers in the validate-first gate section of `tests/db/test_create_schema.py`.
- Executed after the procedure for `scripts/db/create_schema.py` (`seq` 01), whose behavior the tests assert.

## Assumptions

- The module's existing scratch pattern is reused: a file under `tmp_path`, `_make_db_config`, and for rag and session the same two patches as the neighboring gate tests (the vec0-free DDL and a no-op vector extension load); the workflow domain needs no patch.
- "Unchanged" is judged by the schema objects in `sqlite_master`, not by file bytes, because opening a database in write mode rewrites header state before any DDL (verified when the Plan was checked).
- The fingerprint message for a foreign-only file is `missing table ...` or `unexpected table ...` depending on the first finding, so the tests match either wording.

## Design decisions

- One parametrized test covers the three domains and the two foreign kinds (table, view), so every case shares one setup and one set of assertions.
- A separate test uses a table named like SQLite's internal prefix without the underscore, which fails if the name filter ever loses its escape.

## Alternatives considered

N/A: test addition following the neighboring validate-first gate tests.

## Implementation

### Target file
`tests/db/test_create_schema.py`

### Procedure

1. Add two helpers next to the module's existing table-name helper: `_schema_objects` (new), returning the sorted `(type, name)` rows of a database file's `sqlite_master`, and `_create_for_domain` (new), which applies the rag or session patches when needed and calls the matching create function with a given configuration.
2. In the validate-first gate test class, after `test_matching_existing_database_is_accepted`, add the three tests below.

### Method

- `test_foreign_only_database_is_refused_without_adding_objects` (new), parametrized over the domains rag, session, workflow and the kinds table and view: create the file with only the foreign object through `sqlite3`, record the schema objects of it with the new objects helper, call the new create helper inside `pytest.raises(RuntimeError, match=...)` matching either `missing table` or `unexpected table`, and assert the schema objects equal the recorded value afterwards.
- `test_empty_and_missing_database_are_initialized` (new), parametrized over the three domains and the two cases empty file and missing path: call the new create helper, then assert the domain's primary table (`documents`, `sessions`, or `tasks`) is among the table names of the file.
- `test_name_like_internal_prefix_without_underscore_counts_as_existing` (new): create a workflow-domain file holding only a table named sqlitex_data, call the workflow create function, and assert it raises `RuntimeError` and the table list is unchanged.

### Details

- Reuse `_make_db_config` for the typed configuration; do not touch the global configuration or any production path.
- Do not edit or remove any existing test, helper, or assertion in the module.
- For rag and session, enter the patches with `ExitStack` as the neighboring tests do, so they are cleaned up on exit.

## Compatibility considerations

N/A: tests only; no production behavior changes and no existing assertion changes.

## Security considerations

N/A: scratch databases only; no credentials or live data.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format tests/db/test_create_schema.py` and `uv run ruff check tests/db/test_create_schema.py --fix`, then confirm clean.
- `uv run pytest tests/db/test_create_schema.py -q` passes with the new tests and every existing test unchanged.
- Mutation check: temporarily restore the primary-table lookup in the procedure's target, run the new tests and confirm the foreign-only, view-only, and name-edge cases fail, then undo the mutation.
- `uv run pytest tests/deploy -q` and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The new tests pass with the content-based rule in place and the refusal cases fail without it.
- The existing tests of the module pass with their assertions unchanged.
- Every file the tests write is inside a scratch directory.

## Out of Scope

- Changes to `scripts/db/create_schema.py` and to any production module.
- Tests of the fingerprint algorithm and of the init script, which exist already.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two helpers and the three tests (Implementation > Procedure/Method/Details) | Completed | 20261210-113006 | 20261210-113050 | Run after the procedure for `scripts/db/create_schema.py` Step 2 stale check clean; freshness unchanged Files: tests/db/test_create_schema.py; one helper is a module function and the create helper is a static method of the gate test class; mutation check: 7 new tests failed with the primary-table lookup, passed after restore; Step 5: N/A: tests only |
| 2 | Run the validation sequence and the mutation check (`rules/toolchain.md`) | Completed | 20261210-113607 | 20261210-113607 | targeted tests 93 passed; awaiting end-of-batch run End-of-batch: full suite 18970 passed, 1 failed that is not caused by this change (the audit_store maintenance_cli test, which does not import any changed file); diff-cover: no lines with coverage information, because scripts/db/create_schema.py is omitted from coverage by pyproject.toml (covered by 13 new and 80 existing direct tests and a mutation check) |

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
- **Requirement ID**: `REQ-004` (pin the behavior), with `REQ-001`, `REQ-002`, and `REQ-003` as the behaviors it asserts
- **Source issue**: issues/20261210-095507_dbinit002_schema-gate-no-primary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-111353_dbinit002_schema-gate-no-primary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-112141
- **Related target files**: `tests/db/test_create_schema.py`
