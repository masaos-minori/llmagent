## Goal
- Delete `scripts/db/store_impl.py` (166 lines), the unused documents/chunks storage surface (REQ-001, delete route decided by the Plan).

## Scope
**Release unit**: Code and inventory deletion

- In scope: the whole file; `git rm scripts/db/store_impl.py`.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 1.
- `docs/00_index.md` task-scope mapping: N/A, this is a code deletion; no `docs/` file is edited by this procedure.

## Assumptions
- No production consumer constructs `SQLiteVectorStore`/`SQLiteDocumentStore`: at HEAD the only importer is `scripts/db/__init__.py:60-63` (handled by Plan row 4); the only test consumer is the companion test file below (verified at HEAD 2026-12-21).
- The deletion lands in the same commit as Plan rows 3 and 4 (same step 1); `import db` stays green only with those rows.

## Design decisions
- Full-file deletion, not a partial shrink: the file defines only the two deleted classes plus imports (`:14-16` `typing.Any`, `db.helper`, `db.models.DocumentRow`), all serving only those classes.
- The `chunk_insert` manual-sync note disappears with the file, ending the manual drift obligation on the deleted surface (Plan Design).

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`scripts/db/store_impl.py`

### Procedure
- Delete the file with `git rm scripts/db/store_impl.py`. Do not keep a stub or re-export.

### Method
- No content edits; removal only.

### Details
- Classes at HEAD: `SQLiteVectorStore` (`:37`), `SQLiteDocumentStore` (`:75`); module docstring mapping block `:3-10`.

### Companion test files
- `tests/db/test_db_store_impl.py` (Plan row 2, covered by this document)
  - Procedure: delete the file with `git rm tests/db/test_db_store_impl.py` (817 lines; every test targets only `SQLiteVectorStore`/`SQLiteDocumentStore`; `rg` at HEAD shows no other use).
  - Validation: `uv run pytest tests/db -q` stays green with the file gone.

## Compatibility considerations
- Public package surface: `SQLiteDocumentStore`/`SQLiteVectorStore` names vanish from `import db`; no in-repo consumer exists (Plan Assumptions); the single commit is revertable.

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit (both files restore together).

## Validation plan
- `rg "SQLiteDocumentStore|SQLiteVectorStore|db\.store_impl" scripts/ tests/ tools/ registry/ docs/` — nothing outside archived records (AC-001).
- `uv run pytest tests/db -q` — green (AC-002).
- `PYTHONPATH=scripts uv run lint-imports` — 10 contracts kept, 0 broken (AC-002).
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- The file is gone, the `rg` scan yields nothing outside archived records, `tests/db` and `lint-imports` are green, and the gates pass (AC-001, AC-002).

## Out of Scope
- The re-export cleanup in `scripts/db/__init__.py` (Plan row 4), the protocol-body removal in `scripts/db/store_protocols.py` (Plan row 3), and the inventory entries (Plan rows 6 and 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: scripts/db/store_impl.py deleted via git rm (166 lines; classes at :37/:75; no stub, no re-export) |
| 2 | Delete the companion test file per the Companion test files entry | Completed | 20261222-073735 | 20261222-073735 | tests/db/test_db_store_impl.py deleted via git rm (817 lines; all tests targeted only the deleted classes) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | rg scan: remaining hits are only the decision-record entries (Plan rows 11/12 outputs) and the ADR-009 body reference at adr_02_06_009:262, which row 12 declares out of scope; tests/db 744 passed with the file gone; lint-imports 10 contracts kept, 0 broken; gates Pass; end-of-batch full suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-001` (deleted surface; no re-exports of the deleted names)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `scripts/db/store_impl.py`, `tests/db/test_db_store_impl.py`
