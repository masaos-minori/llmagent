## Goal
- Build the Sudachi tokenizer in one place for retrieval and chunking.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The POS filter sets.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Retrieval repeats the chunk-side builder with `object` types and a type ignore, and has two identical log branches.

## Reason for Change
See the source Issue.

## Implementation Intent
Move the Protocol, builder, and split mode to `rag/sudachi_tokenizer.py`; retrieval keeps lazy loading.

## Requirements
- `REQ-001`: One `Dictionary(dict=...).create()` call in scripts/rag, in a module that imports sudachipy only inside its functions.
- `REQ-002`: repository.py has no `type: ignore` and one FTS log call with the same text.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/sudachi_tokenizer.py` | Create (new): Shared Tokenizer Protocol, builder, and split mode. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/rag/ingestion/chunk_japanese.py` `build_sudachi_tokenizer` (checked in Step 2) | `tests/rag/test_rag_repository.py`, `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_japanese.py` | Import the Protocol and split mode from the shared module. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/rag/ingestion/chunk_japanese.py` `Tokenizer` (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Import the builder from the shared module. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/rag/ingestion/chunk_splitter.py` `build_sudachi_tokenizer` (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/repository.py` | Use the shared builder; collapse the log branches. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/rag/repository.py` `_SudachiTokenizer` (checked in Step 2) | `tests/rag/test_rag_repository.py` | Verified |
| `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | Name the shared builder module. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` section 8 (checked in Step 2) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): One `Dictionary(dict=...).create()` call in scripts/rag, in a module that imports sudachipy only inside its functions. `uv run pytest tests/rag tests/deploy -q` passes.
- `AC-2` (`REQ-002`): repository.py has no `type: ignore` and one FTS log call with the same text. `uv run pytest tests/rag tests/deploy -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/rag tests/deploy -q`.
- `REQ-002`: `uv run pytest tests/rag tests/deploy -q`.

## Documentation Impact
The chunking doc names the builder's module.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/sudachi_tokenizer.py` | Create | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/repository.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B.
- rag/sudachi_tokenizer imports sudachipy lazily, so importing retrieval does not load it; chunking loads it at import as before.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/rag/sudachi_tokenizer.py`, `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/repository.py`, `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/rag tests/deploy -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Query and index tokens diverge. → **Mitigation**: Both use the one builder and split mode; FTS Japanese tests run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-232836 | 20261225-232836 |  |
| 2 | Phase 2 | Completed | 20261225-232836 | 20261225-232836 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-232546_01_scripts_rag_sudachi_tokenizer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-232546_02_scripts_rag_ingestion_chunk_japanese.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-232546_03_scripts_rag_ingestion_chunk_splitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-232546_04_scripts_rag_repository.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-232546_05_docs_21_rag_rag_02_08_ingestion_pipeline-shared.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211414_ragtok001_share-sudachi-tokenizer-builder.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-232539
- **Evidence revision**: 4bd43341c2ddad7c3731aaaa1315086ef773748d
- **Related target files**: `scripts/rag/sudachi_tokenizer.py`, `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/repository.py`, `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/sudachi_tokenizer.py` | 1 | AC-1 | `tests/rag/test_rag_repository.py`, `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/chunk_japanese.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/repository.py` | 1 | AC-1 | `tests/rag/test_rag_repository.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/repository.py` | 1 | AC-2 | `tests/rag/test_rag_repository.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | 1 | AC-1 | validation commands | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-232546 -->
