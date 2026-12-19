## Goal

Delete the unused `ChunkJsonRaw` TypedDict and the uncalled `is_already_processed` helper from `scripts/rag/ingestion/pipeline_utils.py` and drop the import that becomes unused (REQ-001, REQ-002), leaving the reader's validation and the writer/reader/drift-gate contract untouched (REQ-005, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/pipeline_utils.py` — `ChunkJsonRaw` (`:360-383`), `is_already_processed` (`:396-398`), and the `NotRequired` name in the typing import (`:15`).
- Companion test files (covered here, no own procedure): `tests/rag/ingestion/test_pipeline_utils_strict.py` and `tests/rag/ingestion/test_chunk_splitter.py` — both are regression pins kept unmodified (Plan Related Tests).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: `ChunkJsonRaw` is defined at `pipeline_utils.py:360-383` and `is_already_processed` at `:396-398`; `rg` across `scripts`, `tests`, `tools` and `deploy` finds no caller or importer of either name (the only sentinel use in `chunk_splitter.py:581` is the unrelated `-0000` publish-order sentinel); `CrawlJsonPayload` (`:57`) and `read_chunk_json` are independent of both (Plan Background).
- `NotRequired` (`:15`) is used only by `ChunkJsonRaw`'s fields (`:365` onward), so the deletion makes it an unused import to drop; `TypedDict` stays for `CrawlJsonPayload` and `ChunkJsonRaw`'s neighbors (Plan "any import that becomes unused").
- `check_evidence_freshness.py` flags 21 paths as changed and several evidence paths (for example `chunk_preparation.py`, `chunk_grouping.py`) as no longer present — churn from the 20261218 merge batch that deleted or renamed those files after the evidence revision; the Plan's live claims were re-verified against the current code (above: the two definitions and their absence of callers hold). The Plan's 18826 B size figure is stale (the module is now larger through the batch edits) but the deletion only shrinks it, so the size claim still holds.
- UNK-01/UNK-02 recommendations taken as the Issue's own recommendation: delete both; the owner can restore `is_already_processed` from history if an out-of-repo caller appears. UNK-03 (a docs-naming-unused-symbols gate) stays an open incidental finding — a separate issue candidate, not this Plan.
- Landing order: the Plan's Scope Dependencies place this Plan after chunkrev007 (whose seq 01/02 procedures edit other definitions of this module and the rag_02_03 payload-shapes sentence) and chunkrev010 (whose seq 01 procedure adds the temp/leftover helpers next to these definitions in the same module); all are generated earlier in this batch. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 12. Sequencing dependency, not a conflict.

## Design decisions

- Deletion, not promotion (Plan UNK-01 recommendation): the payload-shape contract stays in the writer (`_build_chunk_payload`), the reader (`read_chunk_json`) and the drift gate (`tools/check_contract_drift.py`), which is what it is today; a shared raw payload TypedDict would be a new contract (Plan Out-of-Scope).

## Alternatives considered

N/A: promoting `ChunkJsonRaw` to the payload type is recorded in the Plan (UNK-01) and rejected; keeping `is_already_processed` "in case" is rejected per UNK-02 (history is the restore path).

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`

### Procedure
1. Delete the `ChunkJsonRaw` class (`:360-383`) including its docstring (REQ-001).
2. Delete `is_already_processed` (`:396-398`) (REQ-002).
3. Drop `NotRequired` from the typing import at `:15` (it has no remaining use in the module); keep `TypedDict` and `Any` (they still have uses); ruff F401 settles any leftover (Plan "any import that becomes unused").

### Method

Two definition deletions plus one import-name removal; no behavior change — nothing calls either name (REQ-005).

### Details

The module's contract manifest pair (`writer_symbol="_build_chunk_payload"` / `reader_symbol="read_chunk_json"` in `tools/_contract_manifests.py:157-159`) does not name either deleted symbol, so `check_contract_drift.py` stays clean without manifest edits (REQ-006; Plan Out-of-Scope names the manifest only to exclude it from edits here).

## Compatibility considerations

`tests/rag/ingestion/test_pipeline_utils_strict.py` and `tests/rag/ingestion/test_chunk_splitter.py` pass unmodified (they never name the deleted symbols — verified by `rg`); `read_chunk_json`'s key set and validation unchanged (Plan Out-of-Scope); module size decreases (check_module_size stays green).

## Security considerations

N/A: dead-code deletion; no I/O or trust-boundary change.

## Rollback considerations

Restore from history if an out-of-repo caller of `is_already_processed` ever appears (Plan UNK-02 resolution path); otherwise revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion -q` and `uv run python tools/check_contract_drift.py` — green after the deletion (Plan phase 1).
- `uv run rg` for both names across `scripts` shows no remaining reference (AC-1); `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (Plan phase 3).

## Completion criteria

- AC-1: `rg` finds no `ChunkJsonRaw` or `is_already_processed` in `scripts/` (docs are updated by seq 02/03).
- AC-2: mypy and ruff are clean with the reduced import line.

## Out of Scope

Promoting `ChunkJsonRaw` to the payload type, `CrawlJsonPayload`, `read_chunk_json` and its key set, `ChunkMetadata` attribution and the digest keys (chunkrev007), envelope literals (chunkrev002), a docs-naming-unused-symbols gate (UNK-03), and merging small modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120146 | 20261219-120146 | Implemented. ChunkJsonRaw deleted and is_already_processed deleted, NotRequired dropped from the typing import, TypedDict and Any kept (both still used by CrawlJsonPayload and ChunkMetadata). Both definitions verified against the current source before the change, callers searched across scripts, tests, tools and deploy (none). Anchors shifted from the frozen evidence revision, definitions found at 375-396 and 411-413 at read time, constructs verified, treated as shift-only. Finding, the import line already read as the intended one-line form at the second edit, consistent with an automated post-edit unused-import fix; the diff and ruff check confirm the intended end state. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_splitter.py` kept unmodified) | Completed | 20261219-120146 | 20261219-120146 | Zero test-file changes, 163 passed on the two companion files after the deletion. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120147 | 20261219-120147 | ruff format and check, mypy on the file, check_module_size, check_contract_drift green. The contract manifest pair names neither deleted symbol, verified at tools/_contract_manifests.py, so no manifest edit was needed. AC-1 green, rg finds no remaining reference in scripts. Fast gates green for the changed files; the full suite run is recorded at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs pages handled by seq 02/03 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-001` (delete `ChunkJsonRaw`), `REQ-002` (delete `is_already_processed`); supports `REQ-005`/`REQ-006` (reader and drift gate untouched, tests green)
- **Source issue**: issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190300_chunkrev012_unused-chunk-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-232339
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`

## Companion test files
- `tests/rag/ingestion/test_pipeline_utils_strict.py` and `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: no edits — they are the regression pins proving no test depends on the deleted symbols (Plan Related Tests); run green after the deletion.
  - Validation: `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py tests/rag/ingestion/test_chunk_splitter.py -q` green with zero test-file changes.
