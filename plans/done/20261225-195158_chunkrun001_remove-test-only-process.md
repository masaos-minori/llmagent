## Goal
- Remove the test-only `ChunkSplitter.process_all()` entry point.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Chunking rules and artifact format.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Tests exercise an entry point production never takes.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Keep `run_all()` as the one batch entry point and move the tests to it.

## Requirements
- `REQ-001`: `process_all` no longer exists and its tests call `run_all()` without losing assertions.
- `REQ-002`: `run_all()`, `process_file()`, CLI arguments and exit codes are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify: remove `process_all()` and the docstring sentence naming it. | Unused entry point. | `REQ-001`, `REQ-002` | `process_all` (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify: call `run_all()` and assert totals from the written files or result counts. | Calls the removed method. | `REQ-001` | `splitter.process_all(` (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify: drop `process_all` from the error handling sentence. | Names a removed method. | `REQ-001` | error handling (checked in Step 2) | documentation gates | Verified |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify: point the code evidence citation at `run_all()`. | Cites a removed method; the decision text is unchanged. | `REQ-001` | ADR-009 failure bullet (checked in Step 2) | documentation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Other cited evidence of the ADR bullet. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n -w process_all scripts tests docs` returns nothing.
- `AC-2` (`REQ-002`): `tests/rag/ingestion` passes.

## Tests
`uv run pytest tests/rag/ingestion -q` (`REQ-001`).

## Documentation Impact
One sentence in the chunk splitter document and one ADR-009 citation.

## Assumptions
- No out-of-tree caller exists.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Keep `run_all()` as the one batch entry point and move the tests to it.

## Implementation steps
1. **Phase 1: chunk_splitter.py**
   - [ ] Update `scripts/rag/ingestion/chunk_splitter.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_chunk_splitter.py**
   - [ ] Update `tests/rag/ingestion/test_chunk_splitter.py` as its target row states (`REQ-001`)
3. **Phase 3: rag_02_03_ingestion_pipeline-chunksplitter.md**
   - [ ] Update `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` as its target row states (`REQ-001`)
4. **Phase 4: adr_02_06_009_rag-fts5-text-separation.md**
   - [ ] Update `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Unit | `uv run pytest tests/rag/ingestion -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A failed file goes unnoticed in a moved test. → **Mitigation**: Each moved test still asserts the written files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `chunk_splitter.py` | Completed | — | 20261225-195236 |  |
| 2 | Update `test_chunk_splitter.py` | Completed | — | 20261225-195236 |  |
| 3 | Update `rag_02_03_ingestion_pipeline-chunksplitter.md` | Completed | — | 20261225-195236 |  |
| 4 | Update `adr_02_06_009_rag-fts5-text-separation.md` | Completed | — | 20261225-195236 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-195205_01_scripts_rag_ingestion_chunk_splitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-195205_03_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-195205_04_docs_10_adr_adr_02_06_009_rag-fts5-text-separation.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170229_chunkrun001_remove-test-only-process.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-195158
- **Evidence revision**: 6fd37ea36af4bf6c00b5859c8780ec41033d4ce3
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/rag/ingestion/test_chunk_splitter.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 3 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | 4 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-195205 -->
