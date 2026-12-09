## Goal
Write `chunk_index` as an integer in the error sidecar and keep generation-scoped names unchanged when files move to `failed/`.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- `write_error_metadata` builds `metadata` as a string dict (`scripts/rag/ingestion/file_routing.py:132-137`), so the integer needs a `dict[str, object]` annotation; the return type `dict` is unchanged.
- `route` moves files by `path.name` and writes `{path.stem}.error.json`, so generation-scoped names are preserved without a code change; the test row 12 pins it.

## Design decisions
- Replace `str(chunk_index_raw)` (`:145`) with the integer.

## Alternatives considered
Coercing at read time was rejected (the sidecar is the observable artifact).

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`
### Procedure
- Annotate `metadata` as `dict[str, object]` and store `chunk_index_raw` as is.
### Method
- No other change.
### Details
- Sidecar consumers are operations tooling and docs; the docs rows 14 and 19 state the integer.

## Compatibility considerations
Sidecar JSON type changes from string to integer for `chunk_index`; ops tooling reading it as a string must adapt (none in the repository).

## Security considerations
N/A.

## Rollback considerations
Revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py`
- `uv run ruff format scripts/rag/ingestion/file_routing.py`; `uv run ruff check scripts/rag/ingestion/file_routing.py`; `uv run mypy scripts/rag/ingestion/file_routing.py`

## Completion criteria
- The sidecar of a routed failed chunk holds an integer `chunk_index`.

## Out of Scope
The sibling plan's routing-result changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 12 document. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 19 document. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-004 (integer chunk_index in the error sidecar)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/ingestion/file_routing.py`
