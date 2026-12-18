## Goal

Re-point the one test that calls the deleted `RagIngester._read_chunk_json` to the public reader path (REQ-003, REQ-006, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the only code caller of the alias in tests is `tests/rag/ingestion/test_rag_ingester.py:649` (`ingester._read_chunk_json(chunk_path)` inside `TestRagIngester.test_a_read_is_not_refused_at_critical`, `:642`), exactly as the plan's target row states.
- `tests/rag/ingestion/test_ingester.py:5` mentions the alias name only in a docstring; it needs no change (checked by `rg "_read_chunk_json" tests/rag/ingestion`).

## Design decisions
- The test asserts that a read path is never refused by the capacity guard; calling `rag.ingestion.pipeline_utils.read_chunk_json` directly preserves that meaning after the alias is deleted — the assertion is about readability, not about the wrapper object.

## Alternatives considered
- Keep the alias so the test keeps compiling: rejected — deleting the alias is the Plan's Goal; the test re-point is the cheaper half of REQ-006.

## Implementation
### Target file
`tests/rag/ingestion/test_rag_ingester.py`

### Procedure
- Replace `document = ingester._read_chunk_json(chunk_path)` (`:649`) with `document = pipeline_utils.read_chunk_json(chunk_path)` and add the module import (import the module, e.g. `from rag.ingestion import pipeline_utils`).
- Keep the test name, docstring, fixtures, and the `assert document.url == "http://example.com/page"` assertion unchanged.

### Method
- Single-statement edit; no other test in the file references the alias.

### Details
- The `ingester` local built by `_make_ingester(tmp_path)` is now called without assignment: the re-point made it unused (F841 caught this), but the call is still needed because the fixture creates the `chunk/` directory the read path uses.

## Compatibility considerations
- This is the companion edit to seq 05's alias deletion; the file must land in the same implementation unit as seq 05 so the suite never sits broken.
- `tests/rag/ingestion/test_ingester.py:5` docstring mention stays (name in prose, not a call).

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_rag_ingester.py` | the re-pointed test + whole file | `uv run pytest tests/rag/ingestion/test_rag_ingester.py -q` | Green unchanged (all tests) |
| Stale-reference check | Static | `rg "_read_chunk_json" tests/rag/ scripts/` | No code caller remains |

## Completion criteria
- `test_a_read_is_not_refused_at_critical` passes through the public reader; `rg` shows no remaining reference to `_read_chunk_json` outside docstring prose (AC-4).

## Out of Scope
- New counting tests (seq 06); the alias deletion itself (seq 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-133233 | 20261218-134850 | Files: tests/rag/ingestion/test_rag_ingester.py post-archive correction: the re-point orphaned the ingester local (F841); fixture call kept unassigned to create chunk/ |
| 2 | Confirm the re-pointed test is green (with seq 05) | Completed | — | 20261218-133233 | re-pointed test + whole file green (16 passed); rg shows only the test_ingester.py:5 docstring mention |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-133233 | 20261218-134631 | gates green; row 3 closes with the end-of-batch full run |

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
- **Requirement ID**: `REQ-003` (alias deletion forces the re-point); `REQ-006` (test migration)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `tests/rag/ingestion/test_rag_ingester.py`
