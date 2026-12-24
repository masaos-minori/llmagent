## Goal
- A splitter run skips a source whose active generation is complete, including ingested ones.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- The skip check looks for a generation in `chunk/` only; ingested chunks move to `registered/`.
- The re-ingest procedure in rag_05_07 relies on the current behavior.

Adversarial verification (2026-12-24):
- Confirmed: the skip check validates the pointer's generation inside `chunk/`, while ingestion moves only the chunk files to `registered/`; the pointer and manifest stay. Each later run logs a `not valid` warning and re-chunks.
- Crawl file names carry a timestamp (the file modification time for local files), so the same stem means the same source content.
- Embeddings are not repeated: the ingester skips an already registered URL before embedding. The cost is the chunking work and the warning.
- The re-ingest procedure in rag_05_07 runs the splitter without `--force` and would stop working under a skip rule.

## Problem
Repeated runs redo work, and changing it would break the documented re-ingest procedure.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Make the skip check see files that ingestion moved to `registered/`, and keep `--force` for regeneration.

## Requirements
- `REQ-001`: A source whose active generation is complete across `chunk/` and `registered/` is skipped without a warning.
- `REQ-002`: A missing or changed file causes a re-chunk, and `--force` re-chunks every source.
- `REQ-003`: The re-ingest procedures pass `--force` to the splitter.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify: let `validate_generation` take an optional directory for moved files. | It only looks in `chunk/`. | REQ-001, REQ-002; AC-1, AC-2 | `def validate_generation` (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify: have the skip check pass `registered/`. | The pointer stays in `chunk/` while the files move. | REQ-001, REQ-002; AC-1, AC-2 | `_active_generation_id` and `FileRouter.route` (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify: add moved-files, missing-file, force, and re-ingest cases. | No test moves files before a second run. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | existing splitter tests (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify: state the skip rule. | It describes the splitter. | REQ-001; AC-1 | section 3 (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_05_02-execution-guide.md` | Modify: state the skip rule and `--force`. | It describes reruns. | REQ-002; AC-2 | `rg 'chunk_splitter' docs/21_rag` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_05_06-local-file-re-ingestion.md` | Modify: add `--force` to the splitter step. | The procedure relies on re-chunking. | REQ-003; AC-3 | the force re-embedding paragraph (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | Modify: add `--force` to the splitter step. | The procedure relies on re-chunking. | REQ-003; AC-3 | Re-ingestion procedure (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Which files ingestion moves | REQ-001 |
| `scripts/rag/ingestion/crawl_persister.py` | Crawl file naming | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): After ingestion, a second splitter run writes nothing and logs no `not valid` warning.
- `AC-2` (`REQ-002`): Deleting one registered file makes the next run re-chunk that source; `--force` re-chunks all.
- `AC-3` (`REQ-003`): The documented re-ingest procedure produces chunk files and ingestion replaces the URL.

## Tests
- Skip, missing file, force, and re-ingest cases.

## Documentation Impact
rag_02_03, rag_05_02, rag_05_06, and rag_05_07.

## Assumptions
- Crawl file names carry a timestamp, so one stem means one source content.
- The ingester writes no pointer or manifest file and moves only chunk files.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_05_02-execution-guide.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_05_06-local-file-re-ingestion.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Let the generation validation accept each manifest file from `chunk/` or `registered/`, still requiring the recorded SHA-256 and indices 0..n-1. Only the splitter's skip check passes the second directory; the ingester's validation of `chunk/` is unchanged.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003; `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/21_rag/rag_05_02-execution-guide.md`, `docs/21_rag/rag_05_06-local-file-re-ingestion.md`, `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/rag/ingestion/test_chunk_splitter.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: After a forced re-chunk the file names already exist in `registered/`, and routing may leave the new files in `chunk/` → **Mitigation**: The re-ingest test runs the whole procedure; if routing keeps them, fix it in the same change and report it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095525_ragchunk001_decide-source-resplit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-104543
- **Evidence revision**: e67ed525a07f441060c1effb98971637596fdb5e
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/21_rag/rag_05_02-execution-guide.md`, `docs/21_rag/rag_05_06-local-file-re-ingestion.md`, `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_05_02-execution-guide.md` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_05_06-local-file-re-ingestion.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
