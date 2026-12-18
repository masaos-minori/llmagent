# Implementation procedure: scripts/rag/ingestion/document_persistence.py

## Goal

Delete `scripts/rag/ingestion/document_persistence.py` once its `DocumentStore` has landed in `scripts/rag/ingestion/document_manager.py` and every importer points there (REQ-003, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (candidate B of the merge Plan)

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: one class `DocumentStore` at `:20` (`validate_lang` at `:32`, `get_or_create` at `:36`, `insert` at `:83`) plus the module-level `_VALID_LANGS` frozenset at `:16-17`; its only first-party import is `DocumentManager` from `rag.ingestion.document_manager` at `:14`. File is 3347 B; it is not in `tools/check_docstrings_baseline.txt` (its docstring carries an em dash) nor in `tools/check_module_size_baseline.txt`, so deleting it changes no baseline.
- Importers of `rag.ingestion.document_persistence` (repo-wide sweep, re-confirmed): `scripts/rag/ingestion/ingester.py:33`, `scripts/rag/ingestion/transaction_commit.py:18`, `tests/rag/ingestion/test_ingester.py:28`, `tests/rag/ingestion/test_rag_ingester.py:16`, `tests/rag/ingestion/test_ingestion_freshness.py:18` plus a comment at `test_ingestion_freshness.py:130` — all retargeted by seq 05, 06, 07, 08, 09 in the same phase; the docs citation is rewritten by seq 11.
- Landing order: this row is the last act of candidate B, after seq 03 (class landed in `document_manager.py`) and the import retargets (seq 05, 06, 09) with `uv run pytest tests/rag/ingestion -q` green; the whole Plan lands after the ingestrev001/003/005/007/008/011 batches (`20261218-101924`, `-104852`, `-111732`, `-114349`, `-120233`, `-122911`).
- Deploy: `deploy/deploy.sh` rsyncs `scripts/` with `--delete` (verified at the 20261218 re-verification, UNK-04), so the file also disappears from the deployed tree on the next deploy.

## Design decisions
- `git rm` the file after the green suite with the moved class (REQ-003): the class, the `_VALID_LANGS` constant and its comment all move with seq 03; nothing survives the move.
- No shim, no re-export: `rag.ingestion.document_persistence` must not resolve after this Plan (REQ-005 grep read-back).

## Alternatives considered
- Keeping a thin persistence module that re-exports `DocumentStore`: rejected (plan Goal) — the one-way import edge being removed is exactly what the Plan targets.

## Implementation
### Target file
`scripts/rag/ingestion/document_persistence.py`

### Procedure
- Delete the file with `git rm` at the end of candidate B (after seq 03, 05, 06, 09).

### Method
- Plan Phase 2; run the AC-3 grep and the Phase 2 checks immediately after the deletion.

### Details
- AC-3 read-back: `rg -n "document_persistence" scripts tests docs` reports nothing (the sweep record in seq 10 is worded without the old file name, so this grep stays clean).

## Compatibility considerations
- Suite green is the precondition: `uv run pytest tests/rag/ingestion -q` after the deletion (AC-6).
- `DocumentStore(` constructions elsewhere are unchanged apart from the import line; the distinct db-layer `DocumentStore` in `scripts/db/store_protocols.py` and `tests/db/test_db_store_impl.py` is unrelated and never imported this module (20261218 re-verification breakdown of the recorded 64 count).

## Security considerations
N/A: file deletion of an unimported module.

## Rollback considerations
- `git revert` restores the module together with the rest of the candidate B commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_persistence.py` | deletion read-back | `rg -n "document_persistence" scripts tests docs` | No hits (AC-3) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Gates | static | `uv run python tools/check_mock_patch_targets.py`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py` | Clean, no baseline change (AC-5) |

## Completion criteria
- The file is gone, no import or citation names it, and the suite and gates are green (REQ-003, REQ-005, AC-3).

## Out of Scope
- The class move itself (seq 03), the import retargets (seq 05, 06, 07, 08, 09), the docs (seq 10, 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details (candidate B) | Pending | — | — | |
| 2 | N/A: pure deletion, no tests added | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs handled by seq 10, 11 |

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
- **Requirement ID**: `REQ-003` (module deleted); `REQ-005` (old name gone from the tree)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `scripts/rag/ingestion/document_persistence.py`
