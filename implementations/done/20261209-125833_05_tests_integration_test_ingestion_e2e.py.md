## Goal
Update the `ingest_all()` return-shape pin in `tests/integration/test_ingestion_e2e.py` to read the run
summary, and keep the implementation-shape pin on `FileRouter.route`.

## Scope
**Release unit**: summary and exit code with the routing result

- Test-only row (REQ-001, REQ-003, REQ-005, AC-1, AC-3): one return-shape pin changes, one shape pin is
  left intact.

## Assumptions
- The pin at `tests/integration/test_ingestion_e2e.py:48-50` asserts `result is None` for an empty
  `chunk/`; it is the file's only return-value assertion, and it is rewritten to read
  `IngestionRunSummary` (new) counters as row 1 defines them.
- The implementation-shape pin at `tests/integration/test_ingestion_e2e.py:135-143` asserts
  `shutil.move` remains in `inspect.getsource(FileRouter.route)`; row 2 keeps the mechanism, so this pin
  is not modified.

## Design decisions
- Assert the summary's zero counters for the no-files path rather than removing the assertion, so the
  no-op behavior stays pinned (Plan Tests).

## Alternatives considered
N/A: pin update confined to one assertion, no design decision of its own.

## Implementation
### Target file
`tests/integration/test_ingestion_e2e.py`
### Procedure
- Replace `assert result is None` at `tests/integration/test_ingestion_e2e.py:48-50` with the summary read
  (no processed groups, no rejected files, no routing failure) and update the surrounding comment, which
  currently states that `ingest_all()` returns `None`.
- Leave `:135-143` unchanged.
### Method
- The mock config fixture (`rag_src_dir`, `embed_url`) is unchanged; the assertion is the only edit.
### Details
- The comment at `tests/integration/test_ingestion_e2e.py:135-136` that names `shutil.move` and
  `file_routing.py` stays, matching row 2's implementation.

## Compatibility considerations
N/A: test-only change; the ADR-cited capacity pin is a separate row (6).

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/integration/test_ingestion_e2e.py`
- `uv run ruff format tests/integration/test_ingestion_e2e.py`; `uv run ruff check tests/integration/test_ingestion_e2e.py`; `uv run mypy tests/integration/test_ingestion_e2e.py`

## Completion criteria
- The return-shape pin reads the summary and passes, and the implementation-shape pin still asserts
  `shutil.move` in `FileRouter.route` (AC-1, AC-3, AC-4).

## Out of Scope
- The capacity-refusal pin (`tests/integration/test_capacity_policy_invariant.py:258`) — row 6.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `ingest_all()` return-shape pin to read the summary | Completed | 20261209-144014 | 20261209-144014 | plan step 3; the return-shape pin now reads the summary (no groups, no rejected files, no routing failure) and the comment was updated; the shutil.move shape pin at 135-143 unchanged |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261209-144014 | 20261209-144014 | plan step 4; 6 passed; gates pass (ruff, mypy, validation gates); end-of-batch full suite 18623 passed 4 skipped, diff-cover 93% |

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
- **Requirement ID**: REQ-001 (return-shape pin reads the summary), REQ-003 (routing shape stays), REQ-005 (test coverage)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `tests/integration/test_ingestion_e2e.py`
