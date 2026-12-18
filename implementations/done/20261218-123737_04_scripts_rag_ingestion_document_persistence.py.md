# Implementation procedure: scripts/rag/ingestion/document_persistence.py

## Goal

Delete `scripts/rag/ingestion/document_persistence.py` once its `DocumentStore` has landed in `scripts/rag/ingestion/document_manager.py` and every importer points there (REQ-003, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (candidate B of the merge Plan)

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on size and anchors — the landed ingestrev007 batch `20261218-114349` (commit `f83f0cf86`) edited this file after the evidence measurement (3347 B then); live: one class `DocumentStore` at `:20` (`validate_lang` at `:32`, `decide_existing_document` at `:36` — the plan-era name `get_or_create` was renamed by that batch, `insert` at `:78`) plus the module-level `_VALID_LANGS` frozenset at `:16-17` (anchor re-confirmed); its only first-party import is `DocumentManager` from `rag.ingestion.document_manager` at `:12`. File is 3235 B; it is not in `tools/check_docstrings_baseline.txt` (its docstring carries an em dash) nor in `tools/check_module_size_baseline.txt`, so deleting it changes no baseline.
- Importers of `rag.ingestion.document_persistence` (repo-wide sweep, re-measured live): `scripts/rag/ingestion/ingester.py:38`, `scripts/rag/ingestion/transaction_commit.py:18`, `tests/rag/ingestion/test_ingester.py:31`, `tests/rag/ingestion/test_rag_ingester.py:17`, `tests/rag/ingestion/test_ingestion_freshness.py:18` plus a comment at `test_ingestion_freshness.py:126` — retargeted by seq 05, 06, 07, 08, 09 in the same phase. Verification findings: two citing sites the plan-era inventory did not carry, both created by later-landed batches — `tests/rag/ingestion/test_ingester_entry_capacity.py:24` (DocumentStore import) and the docs citations `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md:32` and `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:82`; all three are retargeted in the candidate B phase and the docs rewrite is recorded in seq 11's Assumptions, because the plan's AC-3 read-back `rg -n "document_persistence" scripts tests docs` must be empty. The two plan-era docs citations are rewritten by seq 10/11.
- Landing order: satisfied — this row is the last act of candidate B, after seq 03 (class landed in `document_manager.py`) and the import retargets (seq 05, 06, 09) with `uv run pytest tests/rag/ingestion -q` green; all dependency batches landed before this verification: ingestrev001 `20261218-101924`, ingestrev003 `20261218-104852`, ingestrev005 `20261218-111732`, ingestrev007 `20261218-114349`, ingestrev008 `20261218-120233`, ingestrev011 `20261218-122911`.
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
| Implement the change described in Implementation > Procedure/Method/Details (candidate B) | Completed | 20261218-233704 | 20261218-233704 | reconciliation findings: same get_or_create stale-anchor rename as seq 03; the sweep missed one importer, tests/rag/ingestion/test_ingester_entry_capacity.py:24, its import was retargeted to document_manager (present at origin/master); import consolidation applied per ruff I001 |
| 2 | N/A: pure deletion, no tests added | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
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
