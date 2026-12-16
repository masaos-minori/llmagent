## Goal
- Delete `EmbeddingSchemaError`, `SearchQueryError`, and `UnknownMetadataError` from `scripts/rag/exceptions.py`, keeping every live exception class and the service-boundary catch (REQ-007).

## Scope
**Release unit**: remaining rag vocabulary removal

## Assumptions
- Verified at HEAD 146f02001: `:15-16` is `class EmbeddingSchemaError(RagLayerError, ValueError):`, `:23-24` `SearchQueryError`, `:35-36` `UnknownMetadataError`; the live classes occupy `:11-13`, `:19-21`, `:27-33`, `:39-59` (REQ-007's list: `RagLayerError`, `PipelineValidationError`, `ChunkFormatError`, `TokenizationError`, `RagRerankError`, `RagExpansionError`, `RagPipelineError`, `IngestionFailureReason`). All match the Plan's recorded evidence exactly.
- Re-verified dead at HEAD 146f02001: the only matches for the three names are their declarations plus `docs/21_rag/rag_05_04-error-handling-reference.md:102-105` (seq 09 rewrites that paragraph in this same commit); no `raise` or `except` site names any of them.
- The retrieval-leg catch tuples (`scripts/rag/stages/search.py:60-66` and `:77-83`) already include `ValueError`, so even a hypothetical raise of a deleted `ValueError`-mixed class was already swallowed and counted per leg (Plan Design decision 1 compatibility impact).
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202` catches `RagLayerError` and keeps catching exactly what it catches today (REQ-011; the only outside-module `RagLayerError` reference is `rag_pipeline_service.py:19`).

## Design decisions
- N/A (mechanical row): the Plan fixes the deletions and the replacement wording lives in seq 09's docs paragraph; wiring these classes into the legs instead is rejected (Plan Assumptions: the legs already classify and count failures, and piprev012 owns the taxonomy).

## Alternatives considered
- Wiring `SearchQueryError` into the FTS leg to replace the `SearchDiagnostics.fts_errors` counter - rejected by the Plan (Assumptions): it would add a class the boundary catch does not currently see raised, and piprev012 owns that decision; a future re-declaration together with its raise site is a single commit.

## Implementation
### Target file
`scripts/rag/exceptions.py`

### Procedure
1. Delete `EmbeddingSchemaError` (`:15-16`), `SearchQueryError` (`:23-24`), and `UnknownMetadataError` (`:35-36`), in the commit that also rewrites seq 09's error-handling paragraph and adds `test_dead_exception_classes_not_reintroduced` (new) (REQ-007, REQ-008, REQ-010).
2. Keep the eight live classes, their bases, docstrings, and `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202` byte-identical (REQ-007, REQ-011; AC-2 pins the exact surviving class list).

### Method
- Straight deletion; `rg -n "except .*Error" scripts/rag/stages/search.py` before and after proves no catch site changed (Plan Validation plan).

### Details
- `EmbeddingSchemaError`'s claimed role is already covered: embedding validation today raises `ValueError` from `scripts/rag/llm_client.py:295,299,303` through `first_element_violation` (`scripts/rag/utils.py:15`), and metadata failures already raise the live `ChunkFormatError` (Plan target-files row; `scripts/rag/ingestion/pipeline_utils.py` and `chunk_splitter.py` raise sites).
- `MqeParseError` (`scripts/rag/llm_prompts.py`) is a live `ValueError`-derived class named by the docs hierarchy paragraph; it is not part of this module and not touched (Plan Reference context).

## Compatibility considerations
- AC-6 gates: `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`, and `tests/rag/test_chunk_splitter.py` pass byte-identical.
- `tools/check_docstrings_baseline.txt:226,235` rows for this module and its sibling are file-level rows and stay untouched (REQ-011).

## Security considerations
- N/A: error-handling behavior is unchanged - no catch site changes and no live class is removed (REQ-007, REQ-011).

## Rollback considerations
- One commit restores the three classes, the guard function, and the docs paragraph together (Plan Design decision 1 reversibility; REQ-010 keeps the docs in the same commit for exactly this reason).

## Validation plan
- `rg -n "except .*Error" scripts/rag/stages/search.py`: the two leg catch tuples unchanged (Plan Validation plan).
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`: green (AC-6, AC-7).
- `rg -n "\b(SearchQueryError|EmbeddingSchemaError|UnknownMetadataError)\b" scripts`: no match (AC-1).
- Executed 2026-12-16 (commit 93bd97228): `scripts/rag/stages/search.py` was not touched, so both leg catch tuples are byte-identical; `tests/rag tests/mcp_servers/rag_pipeline` green with 1316 passed; the seq 09 paragraph rewrite landed in the same commit as required by REQ-010.

## Completion criteria
- The module defines exactly the eight surviving classes listed in REQ-007, no catch site changed, and the guard function and docs paragraph exist from the same commit (REQ-007, REQ-008; AC-1, AC-2, AC-6).

## Out of Scope
- The error-handling docs paragraph rewrite itself (seq 09), the retrieval-failure taxonomy (piprev012), the guard module (seq 07), and `MqeParseError` in `scripts/rag/llm_prompts.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the three exception classes with the guard function and the seq 09 paragraph (Plan Phase 6) | Completed | 2026-12-16 | 2026-12-16 | REQ-007, REQ-008; same commit as seq 09 per REQ-010 |
| 2 | Run the catch-tuple scan, the rag and pipeline suites, and the AC-1 scan (Plan Phase 6, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-6, AC-7 |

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
- **Requirement ID**: REQ-007, REQ-011
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `scripts/rag/exceptions.py`
