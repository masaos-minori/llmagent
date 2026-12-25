## Goal
Use the shared UTC formatter for the RAG ingestion timestamps.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: use `format_iso_utc()` for the mtime and `now_iso()` for the `fetched_at` default.

## Assumptions
N/A: none

## Design decisions
- Call the existing helpers; no new code.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`
### Procedure
Modify: use `format_iso_utc()` for the mtime and `now_iso()` for the `fetched_at` default.
### Method
Edit in place; no behavior change.
### Details
Repeats the format string twice.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no security impact.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/rag -q`, ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/rag` returns no hit and `tests/rag` passes. The `tests/rag/ingestion` filename timestamp test passes unchanged.

## Out of Scope
EventBus sites and timestamp parsing.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-200548 | 20261225-200548 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-200548 | 20261225-200548 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-200548 | 20261225-200548 | Implemented and verified |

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
- **Source issue**: issues/20261225-170230_ragtime001_use-shared-utc-timestamp.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200428_ragtime001_use-shared-utc-timestamp.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-200434
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
