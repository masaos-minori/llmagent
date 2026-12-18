# Implementation procedure: scripts/rag/ingestion/chunk_preparation.py

## Goal

Delete `scripts/rag/ingestion/chunk_preparation.py` once its `ChunkFactory` has landed in `scripts/rag/ingestion/embedding.py` and every importer points there (REQ-001, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (candidate A of the merge Plan)

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on size and anchors — the landed ingestrev011 batch `20261218-122911` rewrote this module's docstring, so the file is 3342 B and every class anchor shifted +1; anchors re-measured live: one class `ChunkFactory` at `:24` (constructor at `:27`, `prepare` at `:36`, pass-through `_embed_and_store` at `:71-76`, `_log_ingest_failure` at `:77`); the module imports `concurrent.futures`, `pathlib`, `httpx`, `Logger`, `IngestionFailureReason`, `PreparedChunk` and `EmbeddingService` from `rag.ingestion.embedding` only — no other module imports this file's contents from inside itself. It is not in `tools/check_docstrings_baseline.txt` (its docstring still carries an em dash after the 122911 rewrite) nor in `tools/check_module_size_baseline.txt`, so deleting it changes no baseline.
- Importers of `rag.ingestion.chunk_preparation` (repo-wide sweep, re-measured live): `scripts/rag/ingestion/ingester.py:36`, `tests/rag/ingestion/test_ingester.py:29`, `tests/rag/ingestion/test_rag_ingester.py:15` — all updated by seq 05, 07, 08 in the same phase; docs citations are rewritten by seq 10.
- Landing order: satisfied — this row is the last act of candidate A, after seq 01 (class landed in `embedding.py`) and the import retargets (seq 05, 07, 08) with `uv run pytest tests/rag/ingestion -q` green; all dependency batches landed before this verification: ingestrev001 `20261218-101924`, ingestrev003 `20261218-104852`, ingestrev005 `20261218-111732`, ingestrev007 `20261218-114349`, ingestrev008 `20261218-120233` (commit `2d6b55bc6`), ingestrev011 `20261218-122911` (commit `09c92f60d`). The 122911 batch's seq 02 rewrote this module's docstring before the deletion; its preparation wording is carried into the merged module docstring (seq 01), which is why 011 landed first.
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
| Implement the change described in Implementation > Procedure/Method/Details (candidate A) | Completed | 20261218-233704 | 20261218-233704 | reconciliation finding: the Assumptions claim "not in tools/check_docstrings_baseline.txt" is stale - the file IS in the baseline (line 196, missing separator); no effect on the deletion, the entry disappears with the file and check_docstrings.py stayed clean |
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
- **Requirement ID**: `REQ-001` (module deleted); `REQ-005` (old name gone from the tree)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `scripts/rag/ingestion/chunk_preparation.py`
