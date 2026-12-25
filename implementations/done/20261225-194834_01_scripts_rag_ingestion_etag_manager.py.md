## Goal
Share one freshness timestamp comparison.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add the two functions and use them; remove the private copies.

## Assumptions
N/A: none

## Design decisions
- Add `parse_fetched_at()` and `is_older_than_stored()` to `etag_manager.py`; both guards call them and keep their own guard order.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/rag/ingestion/etag_manager.py`
### Procedure
Modify: add the two functions and use them; remove the private copies.
### Method
Edit in place; no behavior change.
### Details
Owns the error types.

### Companion test files
- `tests/rag/ingestion/test_ingestion_freshness.py`
  - Procedure: Modify: update the docstring naming `_is_stale_update`.
  - Validation: `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Existing tests assert class and message for both sides on both callers.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/rag -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n fromisoformat scripts/rag/ingestion` shows one line. `tests/rag` passes without weakened assertions.

## Out of Scope
Freshness rules and the stored timestamp format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-194943 | 20261225-194943 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-194943 | 20261225-194943 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-194943 | 20261225-194943 | Implemented and verified |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-170229_ragfresh001_share-freshness-timestamp-comparison.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-194827_ragfresh001_share-freshness-timestamp-comparison.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194834
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `tests/rag/ingestion/test_ingestion_freshness.py`
