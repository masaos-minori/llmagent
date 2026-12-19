## Goal

Make the crawl-to-chunk carrier honest in `scripts/rag/ingestion/chunk_splitter.py`: `source_file` gets the documented `""` placeholder, the function takes only the `CrawlDocument`, and the docstring names the six carrier fields that must not be read (REQ-001, REQ-002), with companion tests pinning that no splitter output depends on a placeholder (REQ-003, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — `_crawl_to_chunk_document` (body, signature, docstring) and its single call in `_read_source_data`.
- Companion test file: `tests/rag/ingestion/test_chunk_splitter.py` — the new `TestCrawlToChunkCarrier` (new) class (Plan row 2, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: `_crawl_to_chunk_document(crawl, src_path)` at `chunk_splitter.py:53-69` fills `chunking_strategy="text"`, `chunk_index=0`, `source_file=src_path.name`, `chunk_type=""`, `normalized_content=None` with `generation_id` defaulting to `""`; its only caller is `_read_source_data` at `:463`; no chunk module reads the six carrier fields (the only field reads are in `chunk_grouping.py`, on artifacts from `read_chunk_json`, not the carrier); the written payload takes `source_file` from `_extract_chunk_metadata` (`src_path.name`) and the strategy from its own computation.
- `check_evidence_freshness.py` flagged `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` and `scripts/rag/ingestion/chunk_grouping.py` as changed since the evidence revision; re-verified: rag_02_07 lines 70-76 still describe the single conversion at the `process_file` seam (`_read_source_data`) without mentioning placeholders, and the chunk_grouping changes do not touch the carrier. No Plan correction needed.
- `docs/21_rag/rag_04_dto-models-types.md` (lines 44-47) states crawl artifacts use `""`-style placeholders for `chunking_strategy`/`source_file`/`chunk_type` while the current carrier puts `src_path.name` into `source_file`; setting `""` makes code and docs agree, so rag_04 is read back and left unchanged (REQ-005).
- Cross-plan overlap: the chunkrev006 and chunkrev007 Plans edit nearby statements in this file and state they start from this Plan (Scope Dependencies); `tools/compute_plan_dependency_order.py` reports this Plan `Ready`. Sequencing dependency, not a conflict.

## Design decisions

- Option 1 (taken per UNK-01): keep `ChunkDocument` as the carrier and make its placeholders explicit rather than introduce a pre-chunk DTO in the cross-stage `models_data.py`; `source_file` is a required field, so the redundant `src_path.name` derivation is replaced by `""`, leaving `_extract_chunk_metadata` as the single derivation (REQ-002).
- `chunk_index` keeps its plain `0` (Plan UNK-02 left open; the `generation_id` default `""` already blocks mistaking a carrier for a persisted chunk).

## Alternatives considered

N/A: Option 2 (dedicated DTO in `models_data.py`) needs owner approval and is recorded and rejected in the Plan.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Before editing the code, add the companion test class (see Companion test files) and run groups (b) and (c) green against the current code (Plan phase 1).
2. Change `_crawl_to_chunk_document` (`:53`) to take only `crawl: CrawlDocument`; set `source_file=""` (`:66`); drop the `src_path: Path` parameter (REQ-001).
3. Rewrite the docstring (`:54`): the carrier carries the crawl fields; `chunking_strategy`, `chunk_index`, `source_file`, `chunk_type`, `normalized_content` and `generation_id` are placeholders the splitter does not read.
4. Update the single call in `_read_source_data` (`:463`) to the one-argument form.

### Method
Signature subtraction plus one value change; no other statement changes; `_extract_chunk_metadata` and the payload builder stay untouched (REQ-002, REQ-004).

### Details
The carrier is not persisted anywhere, so the `source_file` value change alters no chunk bytes (REQ-004); `rg -n "data\.source_file|data\.chunk_type|data\.chunking_strategy|data\.chunk_index|data\.generation_id" scripts/rag/ingestion/chunk_splitter.py` must stay empty (AC-2).

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: Add `TestCrawlToChunkCarrier` (new) (Plan Tests): (a) a carrier built from a crawl document has the documented placeholder values — written first against the current `src_path.name` value and adjusted to `""` in phase 2; (b) two carriers differing only in placeholder fields produce identical `_build_chunk_list` output for a text source and a `.md` source; (c) the `process_all` written payload's `source_file` equals the source file name and `chunking_strategy` equals `text` for the text source and `heading` for the `.md` source (REQ-003). Keep `_make_chunk_doc` and the existing carrier-based tests unmodified.
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` green; mutation check with evidence recorded and restore: making `_extract_chunk_metadata` read `data.source_file` instead of `src_path.name` fails (c) or (b) (REQ-006, AC-3). `TestChunkPayloadKeyContract`, the snapshot tests, `test_generation_lifecycle.py` and `test_pipeline_utils_strict.py` pass unmodified (REQ-004, AC-2).

## Compatibility considerations

Written chunk bytes unchanged, so no generation retirement (REQ-004); `scripts/rag/models_data.py` and the reader side untouched; `check_contract_drift.py` clean (AC-5). rag_02_07 gets its seam sentence from the sibling procedure (seq 03).

## Security considerations

N/A: internal conversion only; no trust-boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion -q` — green (Plan phase 2).
- `uv run mypy scripts`, `uv run python tools/check_contract_drift.py`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (AC-5).

## Completion criteria

- AC-1: `rg` shows the one-argument definition and call; the docstring names the placeholders.
- AC-2: no carrier-field reads appear in the module; payload and snapshot tests green unmodified.
- AC-3: the three test groups pass and the mutation result is recorded.

## Out of Scope

Option 2 (pre-chunk DTO), `ChunkDocument` fields and defaults, `read_chunk_json` and `validate_generation`, the envelope literals (chunkrev002), the `isinstance` guards (chunkrev006), metadata key duplication (chunkrev007), and the docs page (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | _crawl_to_chunk_document now takes only the CrawlDocument, source_file is '', the docstring names the six placeholder fields, and the single call in _read_source_data is the one-argument form. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py`) | Completed | 20261219-084959 | 20261219-084959 | TestCrawlToChunkCarrier: groups (b) and (c) green against the current code first; group (a) pinned src_path.name in phase 1 and was adjusted to '' after the code change. Existing carrier-based tests unmodified. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | AC-2: the carrier-field rg stays empty. Mutation recorded and restored: making _extract_chunk_metadata read data.source_file failed group (c). Full tests/rag/ingestion green (610 passed); mypy, check_contract_drift, ruff, module size clean. Test note: group (c) needs one isolated rag-src root per source so the .active generation state cannot carry over. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by sibling procedure seq 03; rag_04 read back, left unchanged. |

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
- **Requirement ID**: `REQ-001` (one-argument carrier, `""` placeholder, docstring), `REQ-002` (single `source_file` derivation), `REQ-004` (bytes unchanged, models untouched); via the companion row also `REQ-003` (carrier and independence tests), `REQ-006` (mutation evidence)
- **Source issue**: issues/20261215-004505_chunkrev005_chunk-document-carrier.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185636_chunkrev005_chunk-document-carrier.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225834
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
