# Implementation procedure: scripts/rag/ingestion/chunk_preparation.py

## Goal

Delete `scripts/rag/ingestion/chunk_preparation.py` once its `ChunkFactory` has landed in `scripts/rag/ingestion/embedding.py` and every importer points there (REQ-001, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (candidate A of the merge Plan)

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: one class `ChunkFactory` at `:23` (constructor at `:26`, `prepare` at `:35`, pass-through `_embed_and_store` at `:70-75`, `_log_ingest_failure` at `:76`); the module imports `concurrent.futures`, `pathlib`, `httpx`, `Logger`, `IngestionFailureReason`, `PreparedChunk` and `EmbeddingService` from `rag.ingestion.embedding` only — no other module imports this file's contents from inside itself. File is 3239 B (3615 B at the evidence revision; the unreachable re-test branch was already removed by the landed ingestrev008 batch at commit `2d6b55bc6`); it is not in `tools/check_docstrings_baseline.txt` (its docstring carries an em dash) nor in `tools/check_module_size_baseline.txt`, so deleting it changes no baseline.
- Importers of `rag.ingestion.chunk_preparation` (repo-wide sweep, re-confirmed): `scripts/rag/ingestion/ingester.py:31`, `tests/rag/ingestion/test_ingester.py:26`, `tests/rag/ingestion/test_rag_ingester.py:14` — all updated by seq 05, 07, 08 in the same phase; docs citations are rewritten by seq 10.
- Landing order: this row is the last act of candidate A, after seq 01 (class landed in `embedding.py`) and the import retargets (seq 05, 07, 08) with `uv run pytest tests/rag/ingestion -q` green; the whole Plan lands after the ingestrev001/003/005/007/011 batches (`20261218-101924`, `-104852`, `-111732`, `-114349`, `-122911`); the ingestrev008 batch `20261218-120233` has already landed at HEAD (commit `2d6b55bc6`). The ingestrev011 batch `20261218-122911` seq 02 rewrites this module's docstring before the deletion; its preparation wording is carried into the merged module docstring (seq 01), which is why 011 lands first.
- Deploy: `deploy/deploy.sh` rsyncs `scripts/` with `--delete` (verified at the 20261218 re-verification, UNK-04), so the file also disappears from the deployed tree on the next deploy.

## Design decisions
- `git rm scripts/rag/ingestion/chunk_preparation.py` after the green suite with the moved class (REQ-001): nothing survives the move; the module has no side effects beyond the class and the duplicate `logger` line that seq 01 deliberately does not carry over.
- No shim, no re-export: `rag.ingestion.chunk_preparation` must not resolve after this Plan (REQ-005 grep read-back).

## Alternatives considered
- Keeping an empty forwarding module: rejected (plan Goal) — the indirection is exactly what the Plan removes; a forwarding module would keep the AC-1 grep non-empty.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_preparation.py`

### Procedure
- Delete the file with `git rm` at the end of candidate A (after seq 01, 05, 07, 08).

### Method
- Plan Phase 1; run the AC-1 grep and the Phase 1 checks immediately after the deletion.

### Details
- AC-1 read-back: `rg -n "chunk_preparation" scripts tests docs` reports nothing (the sweep record in seq 10 is worded without the old file name, so this grep stays clean).

## Compatibility considerations
- Suite green is the precondition: `uv run pytest tests/rag/ingestion -q` after the deletion (AC-6).
- No service entry or `deploy/` file names this module (plan Design, re-confirmed by the sweep).

## Security considerations
N/A: file deletion of an unimported module.

## Rollback considerations
- `git revert` restores the module together with the rest of the candidate A commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_preparation.py` | deletion read-back | `rg -n "chunk_preparation" scripts tests docs` | No hits (AC-1) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Gates | static | `uv run python tools/check_mock_patch_targets.py`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py` | Clean, no baseline change (AC-5) |

## Completion criteria
- The file is gone, no import or citation names it, and the suite and gates are green (REQ-001, REQ-005, AC-1).

## Out of Scope
- The class move itself (seq 01), the import retargets (seq 05, 07, 08), the docs (seq 10, 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details (candidate A) | Pending | — | — | |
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
- **Requirement ID**: `REQ-001` (module deleted); `REQ-005` (old name gone from the tree)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `scripts/rag/ingestion/chunk_preparation.py`
