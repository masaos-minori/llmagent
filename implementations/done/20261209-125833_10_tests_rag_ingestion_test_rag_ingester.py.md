## Goal
Update the capacity-refusal return-shape pin in `tests/rag/ingestion/test_rag_ingester.py` to read the run
summary, while the no-op and side-effect pins stay green.

## Scope
**Release unit**: summary and exit code with the routing result

- Test-only row added by the 2026-12-09 amendment (REQ-001, AC-1): one return-shape pin changes; the
  side-effect pins are not modified.

## Assumptions
- The pin at `tests/rag/ingestion/test_rag_ingester.py:579` asserts `report is None` for a capacity-critical
  refusal; it is the shape the run summary replaces, so it reads `IngestionRunSummary` (new) with zero
  counters as row 1 defines it.
- The pins at `tests/rag/ingestion/test_rag_ingester.py:249` (unavailable verification through
  `check_consistency` returning `None`) and `:566-574` (no connection opened, no commit, artifacts left in
  `chunk/`) pin behavior this Plan preserves, so they stay green unchanged (Plan Historical).
- The docstring at `tests/rag/ingestion/test_rag_ingester.py:567` states that the refusal "reports the
  outcome it already has for a run that did nothing"; that wording already fits a zero-counter summary, so
  only the assertion changes.

## Design decisions
- Keep the side-effect assertions as the evidence of the refusal path; the summary read replaces the shape
  assertion only, so the test still proves nothing was written.

## Alternatives considered
N/A: pin update confined to one assertion, no design decision of its own.

## Implementation
### Target file
`tests/rag/ingestion/test_rag_ingester.py`
### Procedure
- Replace `assert report is None` at `tests/rag/ingestion/test_rag_ingester.py:579` with a read of the
  summary returned at `:575`: no processed groups, no routing failure, and no verification performed.
- Keep `:249` and `:566-574` unchanged; the `not mock_helper.called` and the log-message assertions stay.
### Method
- No fixture change; `_make_ingester`, `_ListHandler`, and `self._critical()` are used as they are.
### Details
- If the nothing-run exit code is confirmed as `1` or `0` (row 1's Assumptions), the exit-code assertion for
  this path lives in row 3's document, not here.

## Compatibility considerations
N/A: test-only change; the ADR-cited capacity invariant is row 6's document.

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_rag_ingester.py`
- `uv run pytest tests/rag/ingestion/` (regression)
- `uv run ruff format tests/rag/ingestion/test_rag_ingester.py`; `uv run ruff check tests/rag/ingestion/test_rag_ingester.py`; `uv run mypy tests/rag/ingestion/test_rag_ingester.py`

## Completion criteria
- The refusal is read through the summary, the no-op and side-effect pins still pass, and the artifacts stay
  in `chunk/` for a later run (AC-1, AC-4).

## Out of Scope
- The thirteen call-site pins in `tests/rag/ingestion/test_rag_ingestion_pipeline.py` (reference row,
  behavior preserved).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the capacity-refusal return-shape pin to read the summary | Completed | 20261209-144014 | 20261209-144014 | plan step 3 (amendment 2026-12-09); the shape pin reads the summary (zero counters, routing failures zero, verification not run); :249 and :566-574 pins unchanged |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261209-144014 | 20261209-144014 | plan step 4; 16 passed; the 2 mypy findings are the baseline of this file; end-of-batch full suite 18623 passed 4 skipped, diff-cover 93% |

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
- **Requirement ID**: REQ-001 (return-shape pin reads the run summary)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `tests/rag/ingestion/test_rag_ingester.py`
