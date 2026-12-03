## Goal

Refuse index refresh and `index_paths` at `critical` in the mdq service, while safe reads stay available (REQ-005, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/mdq/mdq_service.py`.

## Assumptions
- The level is read from the shared revalidation tracker for `mdq.sqlite`; this module takes no measurement.
- Refusal reuses the failure shape the service already reports through its error types, so no new exception type is introduced.

## Design decisions
- Admission sits at this owning write path, not in a generic gate (ADR-008 DD-25 prohibits a generic capacity gate).
- A refused refresh must not be reported as `refresh_in_progress`: the guard returns before `self._is_indexing` is set, so the health body does not claim work that was not performed.
- A `dry_run` request is a decision-only path, not a write, so it stays available at critical.
- Reads (search and snippet paths) are not guarded.

## Alternatives considered
- Refusing the read paths as well — rejected: AC-4 keeps safe reads available from a consistent index.
- Refusing only `index_paths` and not the scheduled refresh — rejected: both are write paths on the same store.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_service.py`
### Procedure
- Add a guard at the entry of `index_paths` and at the incremental refresh entry that consults the level for `mdq.sqlite` and refuses the write when the level is critical.
- Keep the guard outside the lock acquisition so a refusal does not serialize against a running index.
### Method
- The guard reads the level from the tracker through the store-to-path map; the indexing code is unchanged.
- A refusal is reported through the service's existing error path, so the caller sees a failure, not a planned outcome.
### Details
- A refusal does not change `self._is_indexing` or `refresh_in_progress`.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
  - Procedure: add an admission case that asserts index refresh and `index_paths` are refused at critical and that reads stay available.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` reports the new case passing.

## Compatibility considerations
- The module has 3 importers; the guard is additive and the public signatures stay the same.

## Security considerations
- No new boundary; the guard only declines a write.

## Rollback considerations
- Revert the commit; the guard has no consumer outside the tests.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A critical `mdq.sqlite` refuses refresh and indexing, reports a failure, and keeps reads available (AC-4).

## Out of Scope
- The configuration model, the vocabulary, the collector, and readiness reporting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1 and 18 |
| 2 | Add or update tests per Validation plan (companion `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
- **Requirement ID**: `REQ-005`, `AC-4`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
