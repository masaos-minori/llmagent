## Goal
Turn the extra-key pin into envelope validation tests: value checks, version rejection, cross-artifact-type rejection, required `generation_id`.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on row 1.

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_pipeline_utils_strict.py`
### Procedure
- In `tests/rag/ingestion/test_pipeline_utils_strict.py`, add `schema_version`, `artifact_type`, `created_by`, and `generation_id` to `CHUNK_PAYLOAD` and the crawl payload constants, change `test_extra_key_raises` (`:182`) so only genuinely unknown keys raise, and add cases: missing envelope key, wrong type, `schema_version` `"2"`, a chunk payload read by `read_crawl_json`, a crawl payload read by `read_chunk_json`, a malformed `generation_id`, and a valid payload returning the id.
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
- `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py`
- `uv run ruff format tests/rag/ingestion/test_pipeline_utils_strict.py`; `uv run ruff check tests/rag/ingestion/test_pipeline_utils_strict.py`

## Completion criteria
- AC-2 is covered: both cross-type reads and an unsupported version are rejected; accepted payloads carry a generation id.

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
- **Requirement ID**: REQ-001, REQ-005 (envelope pins)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_pipeline_utils_strict.py`
