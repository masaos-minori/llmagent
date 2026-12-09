## Goal
Document active-generation resolution and cross-artifact-type rejection at the canonical reader.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Shares this file with the embedding validation plan (already landed: response-boundary text) and the ingest-exit-routing plan; edit different sections only.
- Written in English per `rules/skill-runtime.md` Output language; write from the final behavior after the code rows land.

## Design decisions
- In `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:40-42` and the glob description, state that `read_chunk_json()` rejects a crawl artifact and an unsupported version, and that ingestion resolves only the active generation per stem.
- State that the grouping key has no `chunk_type` and carries `generation_id`, so text and code chunks of one generation form one group.

## Alternatives considered
N/A: documentation-only row.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
### Procedure
- In `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:40-42` and the glob description, state that `read_chunk_json()` rejects a crawl artifact and an unsupported version, and that ingestion resolves only the active generation per stem.
- State that the grouping key has no `chunk_type` and carries `generation_id`, so text and code chunks of one generation form one group.
### Method
- Edit only the named section; keep neighbouring rows and tables intact.
### Details
- Run `uv run python tools/run_validation_gates.py` after the edit.

## Compatibility considerations
N/A: documentation-only row.

## Security considerations
N/A: documentation-only row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (docs consistency gate, stale-claim and Needs-Confirmation checks)

## Completion criteria
- The cited claim states the final behavior; the docs gate reports no new finding.

## Out of Scope
Code and test changes; sections of the same file owned by sibling plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the documentation section described in Implementation > Procedure | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Run the docs gate: `uv run python tools/run_validation_gates.py` | Completed | 20261209-104337 | 20261209-104337 | full suite 18569 passed 4 skipped; diff-cover 100% on measured files (pipeline_utils, chunk_splitter, ingester are in the coverage omit list and are verified by their tests); ruff, mypy, lint-imports 10 kept, module-size, radon, docs gates passed 20261209 |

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
- **Requirement ID**: REQ-002, REQ-003, REQ-006, AC-1, AC-4
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
