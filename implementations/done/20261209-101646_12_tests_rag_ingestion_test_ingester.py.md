## Goal
Update the sidecar pins for the integer `chunk_index` and add the active-generation resolution pins; keep the chunk fixtures valid under the strict reader.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on rows 1, 2, 5, 6, and 21. This file is also a target of the ingest-exit-routing plan; keep edits local.

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`
### Procedure
- In `tests/rag/ingestion/test_ingester.py`, give `_write_chunk` payloads the envelope and a `generation_id` (`_DEFAULT_CHUNK` and its helpers), update the sidecar assertions (`:187-190`, `:850`, `:905-907`) to compare an integer, and add pins: `ingest_all` ingests only the active generation of a stem and ignores a stale generation; a failed chunk keeps its generation-scoped name in `failed/`.
### Method
- Build artifacts with the real writers or the shared fixture helper so the strict reader sees valid envelopes.
### Details
- Keep every pre-existing pin that is unrelated to the envelope or key change unchanged.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py`
- `uv run ruff format tests/rag/ingestion/test_ingester.py`; `uv run ruff check tests/rag/ingestion/test_ingester.py`

## Completion criteria
- Sidecar and resolution pins pass; the wrong-size embedding and group-check pins from the embedding plan stay green.

## Out of Scope
Source changes; sibling plan test changes in the same file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add or update the tests described in Implementation > Procedure | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261209-104337 | 20261209-104337 |  |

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
- **Requirement ID**: REQ-004, REQ-005 (sidecar integer and active-generation pins)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
