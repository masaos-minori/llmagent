## Goal

Verify a restored session database with the configured mode: no sqlite-vec load and the mode fingerprint in the disabled mode (`REQ-004`, ADR-008 INV-21 recovery half).

## Scope
**Release unit**: mode-switch

`_run_logical_verification` and `_verify_session_logic`.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Overlap judgment (compatible): the RAG embedding-validation Plan (ragrem009) and the consistency-probe Plan (ragrem003) also edit this module for RAG vector-element and probe reporting; this change only threads the session mode and whichever lands second adapts to the other's signatures.
- The explicit-path helper expresses the mode through `sqlite_vec_so`: empty means no extension and `session_vector_enabled` false (helper procedure).
- The history note `implementations/done/20261115-075008_1_scripts_db_recovery_verification.py.md` made verification load sqlite-vec; this change keeps that for the enabled mode and the `rag` target.

## Design decisions

- In `_run_logical_verification` compute `vec_so = "" if target == "session" and not db_config.session_vector_enabled else db_config.sqlite_vec_so` and pass it as `sqlite_vec_so`.
- `_verify_session_logic(db)` calls `check_session_consistency(db, vector_enabled=db.session_vector_enabled)`.

## Alternatives considered

Passing the mode into every verifier through the `_LOGICAL_VERIFIERS` signature was rejected: the helper already carries it.

## Implementation
### Target file
`scripts/db/recovery_verification.py`

### Procedure
- Implement the `vec_so` selection and update the docstring paragraph about the extension path.
- Update `_verify_session_logic` as in Design decisions.

### Method
- Keep the read-only open and the existing exception handling (`sqlite3.Error` and the fingerprint `RuntimeError`).

### Details
- `rag` verification is unchanged.
- The fingerprint refusal text is still quoted verbatim for the operator.

### Companion test files
- `tests/db/test_db_recovery.py`
  - Procedure: Add cases on a real temporary database (not the mocked helper used by the other tests): a vector-disabled session database verifies as consistent with `sqlite_vec_so` unused; a database of the other mode and an invalid backup are rejected fail-closed in both modes.
  - Validation: `uv run pytest tests/db/test_db_recovery.py` passes.

## Compatibility considerations

Enabled-mode behavior is unchanged; a vector-disabled database can now be verified on a host without sqlite-vec.

## Security considerations

Fail-closed behavior is preserved: any open or fingerprint failure returns `(False, ...)`.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_db_recovery.py tests/integration/test_session_recovery.py`.

## Completion criteria

- Restore verification passes for a healthy database of each mode and fails closed for a mismatched or invalid one.

## Out of Scope

- RAG verification changes (other Plans).
- `recovery.py` and `recovery_restore.py` (no vector code, Reference rows).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-124705 | 20261208-124705 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-004` (restore verification follows the mode)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/db/recovery_verification.py`, `tests/db/test_db_recovery.py`
