## Goal
Update the routing pins in `tests/rag/ingestion/test_ingester.py` so they read the structured route
result, and keep the sidecar and mixed-routing pins consistent with the journal entry.

## Scope
**Release unit**: summary and exit code with the routing result

- Test-only row (REQ-003, REQ-005, AC-3): the pins that observe `route()` through its current `None`
  return are updated; the characterization pins stay green.

## Assumptions
- `route()` returns `RoutingResult` (new) as row 2 defines it; the pins read that result instead of
  asserting the return is `None`.
- Filesystem assertions (file present in `failed/`, sidecar written) stay as they are; only the
  return-shape assertions change (Plan Historical: this Plan adds journal behavior to the locks rather
  than replacing them).

## Design decisions
- Keep the existing helper `_error_reasons` (`tests/rag/ingestion/test_ingester.py:190-193`) as the
  sidecar reader and add the journal assertion beside it, not in place of it.

## Alternatives considered
N/A: pin update confined to assertions, no design decision of its own.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`
### Procedure
- Mixed-routing pins at `tests/rag/ingestion/test_ingester.py:852-857`: read the status of the moved and
  failed entries from `route()`'s result; keep the `failed/` and `.error.json` existence assertions.
- Unknown-reason pins at `tests/rag/ingestion/test_ingester.py:998-1011`: keep the WARNING assertion and
  add that the returned result carries the unknown reason as `failure_reason`.
- The sidecar read helper `_error_reasons` (`tests/rag/ingestion/test_ingester.py:190-193`) is not changed;
  the tests that call it gain one assertion that the journal entry for the same stem records the same
  `failure_reason`.
- Step 3a verification finding (20261209): the second-run pin at `tests/rag/ingestion/test_ingester.py:1328`
  asserts `ingest_all()` returns `None`, which the new summary return breaks. It is part of this row and must
  read the summary instead: zero counters with the verification state unavailable, keeping the drained-file
  assertions.
### Method
- No fixture changes: `tmp_path`, the in-memory schema, and `FileRouter(tmp_path / "registered", chunk_dir)`
  construction stay as they are.
### Details
- The journal file in these tests is the one derived from `self._chunk_dir.parent`
  (`scripts/rag/ingestion/file_routing.py:50`), so no new fixture path is needed.

## Compatibility considerations
N/A: test-only change; no consumer reads test assertions.

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py`
- `uv run pytest tests/rag/ingestion/` (regression)
- `uv run ruff format tests/rag/ingestion/test_ingester.py`; `uv run ruff check tests/rag/ingestion/test_ingester.py`; `uv run mypy tests/rag/ingestion/test_ingester.py`

## Completion criteria
- The routing pins read the structured result, the sidecar and mixed-routing pins stay green, and the
  journal entry is asserted for the same failure reason (AC-3, AC-4).

## Out of Scope
- The retryable behavior for transient DB errors (`tests/rag/ingestion/test_ingester.py:1442-1444`):
  behavior preserved, must stay green, not modified.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the routing pins to read the structured route result | Completed | 20261209-144014 | 20261209-144014 | plan step 3; 8 journal mirror pins plus the read of the structured route result (statuses, destination, failure_reason) and the summary read for the drained second run; pins read route() through the _route_capture helper rather than a MagicMock spy, mixed-group pins compare by source stem |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261209-144014 | 20261209-144014 | plan step 4; 49 passed; the 107 mypy findings are the baseline of this file (checked against HEAD); the repeated pin insertion is now tools/append_journal_assertions.py registered in tools/TOOL_DESCRIPTIONS.md; end-of-batch full suite 18623 passed 4 skipped, diff-cover 93% |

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
- **Requirement ID**: REQ-003 (structured routing results observed by the pins), REQ-005 (test coverage)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
