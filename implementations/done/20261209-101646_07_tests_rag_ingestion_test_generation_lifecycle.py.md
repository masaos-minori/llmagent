## Goal
Create the generation-lifecycle tests: activation failure, hash mismatch, missing file, count mismatch, partial generations, cross-type grouping, and index continuity.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on rows 1, 2, 3, and 21.
- `tests/rag/ingestion/` modules under `tests/` carry no taxonomy requirement (only `tests/agent` and `tests/shared` are classified).

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_generation_lifecycle.py` (new)
### Procedure
- Create `tests/rag/ingestion/test_generation_lifecycle.py` (new) driving the real `ChunkSplitter` and `pipeline_utils` helpers in `tmp_path`.
- Cases: `os.replace` raising for the pointer leaves the previous pointer and files and removes the new generation's files; a tampered file (hash mismatch), a deleted file, and a manifest `expected_count` mismatch each make `validate_generation` raise before activation; `select_active_chunk_files` never returns files of a non-active generation or a partial set; a document with text and several code blocks stores contiguous indices `0..n-1` and groups as one `ChunkGeneration`; identical content rebuilds to the same id and the forced rebuild is a no-op rewrite; the previous generation is removed only after activation.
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
- `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py`
- `uv run ruff format tests/rag/ingestion/test_generation_lifecycle.py`; `uv run ruff check tests/rag/ingestion/test_generation_lifecycle.py`

## Completion criteria
- Each acceptance item AC-1 and AC-3 has a passing test, including failure injection.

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
- **Requirement ID**: REQ-003, REQ-005, REQ-002 (lifecycle and failure injection)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_generation_lifecycle.py`
