## Goal
- RAG code chains causes and splits long functions.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Refactor chunk_japanese.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Refactor chunk_splitter.py | Apply the flatter idiom. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Refactor crawl_persister.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/crawler.py` | Refactor crawler.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/document_manager.py` | Refactor document_manager.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/etag_manager.py` | Refactor etag_manager.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/file_routing.py` | Refactor file_routing.py | Apply the flatter idiom. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/http_fetcher.py` | Refactor http_fetcher.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/ingester.py` | Refactor ingester.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/link_discovery.py` | Refactor link_discovery.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Refactor orchestrator.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/pipeline_utils.py` | Refactor pipeline_utils.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/ingestion/robots.py` | Refactor robots.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/llm_prompts.py` | Refactor llm_prompts.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/repository.py` | Refactor repository.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/stage.py` | Refactor stage.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |
| `scripts/rag/stages/search.py` | Refactor search.py | Narrow `Any` where a concrete type exists. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/rag` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/rag` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/rag`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: PipelineStage.run keeps **kwargs: Any.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/crawler.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/document_manager.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/etag_manager.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/file_routing.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/ingester.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/link_discovery.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/ingestion/robots.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/llm_prompts.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/repository.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/stage.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/stages/search.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor chunk_japanese.py (`scripts/rag/ingestion/chunk_japanese.py`; REQ-001)
   - [x] Refactor chunk_splitter.py (`scripts/rag/ingestion/chunk_splitter.py`; REQ-001)
   - [x] Refactor crawl_persister.py (`scripts/rag/ingestion/crawl_persister.py`; REQ-001)
   - [x] Refactor crawler.py (`scripts/rag/ingestion/crawler.py`; REQ-001)
   - [x] Refactor document_manager.py (`scripts/rag/ingestion/document_manager.py`; REQ-001)
   - [x] Refactor etag_manager.py (`scripts/rag/ingestion/etag_manager.py`; REQ-001)
   - [x] Refactor file_routing.py (`scripts/rag/ingestion/file_routing.py`; REQ-001)
   - [x] Refactor http_fetcher.py (`scripts/rag/ingestion/http_fetcher.py`; REQ-001)
   - [x] Refactor ingester.py (`scripts/rag/ingestion/ingester.py`; REQ-001)
   - [x] Refactor link_discovery.py (`scripts/rag/ingestion/link_discovery.py`; REQ-001)
   - [x] Refactor orchestrator.py (`scripts/rag/ingestion/orchestrator.py`; REQ-001)
   - [x] Refactor pipeline_utils.py (`scripts/rag/ingestion/pipeline_utils.py`; REQ-001)
   - [x] Refactor robots.py (`scripts/rag/ingestion/robots.py`; REQ-001)
   - [x] Refactor llm_prompts.py (`scripts/rag/llm_prompts.py`; REQ-001)
   - [x] Refactor repository.py (`scripts/rag/repository.py`; REQ-001)
   - [x] Refactor stage.py (`scripts/rag/stage.py`; REQ-001)
   - [x] Refactor search.py (`scripts/rag/stages/search.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/rag -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212710_01_scripts_rag_ingestion_chunk_japanese.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_02_scripts_rag_ingestion_chunk_splitter.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_03_scripts_rag_ingestion_crawl_persister.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_04_scripts_rag_ingestion_crawler.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_05_scripts_rag_ingestion_document_manager.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_06_scripts_rag_ingestion_etag_manager.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_07_scripts_rag_ingestion_file_routing.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_08_scripts_rag_ingestion_http_fetcher.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_09_scripts_rag_ingestion_ingester.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_10_scripts_rag_ingestion_link_discovery.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_11_scripts_rag_ingestion_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_12_scripts_rag_ingestion_pipeline_utils.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_13_scripts_rag_ingestion_robots.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_14_scripts_rag_llm_prompts.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_15_scripts_rag_repository.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_16_scripts_rag_stage.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212710_17_scripts_rag_stages_search.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205531_r2rag001_ragcode-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212709
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/robots.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/repository.py`, `scripts/rag/stage.py`, `scripts/rag/stages/search.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/ingestion/chunk_japanese.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/crawl_persister.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/crawler.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/document_manager.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/file_routing.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/http_fetcher.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/ingester.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/link_discovery.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/robots.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/llm_prompts.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/repository.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/stage.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/stages/search.py` | 1 | AC-1 | `tests/rag` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212710 -->
