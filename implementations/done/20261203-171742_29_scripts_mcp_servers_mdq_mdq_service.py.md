## Goal

Refuse index refresh and `index_paths` at `critical` in the mdq service, while safe reads stay available (REQ-005, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/mdq/mdq_service.py`.

## Assumptions
- The level is read from the shared revalidation tracker for `mdq.sqlite`; this module takes no measurement.
- Refusal reuses the failure shape the service already reports through its error types, so no new exception type is introduced.

## Design decisions
- Admission sits at this owning write path, not in a generic gate (ADR-008 DD-25 prohibits a generic gate).
- A refused refresh must not be reported as `refresh_in_progress`: the guard returns before `self._is_indexing` is set, so the health body does not claim work that was not performed.
- A `dry_run` request is a decision-only path, not a write, so it stays available at critical.
- Reads (search and snippet paths) are not guarded.
- Correction on the guard placement: the two write entries are `index_paths` (`scripts/mcp_servers/mdq/mdq_service.py:351`) and `refresh_index` (`:372`), and both acquire the lock before `req.dry_run` is read. A guard placed outside the lock cannot also exclude `dry_run`, so the guard is placed at the entry of each method, before the lock acquisition, and skips a `dry_run` request: a decision-only request reaches its existing preview path, and a write request is refused before the lock, so it never serializes against a running index.
- Correction on the failure shape: the closed domain vocabulary in `scripts/mcp_servers/mdq/mdq_error_codes.py:36-46` cannot carry a capacity code, and no test file that pins it is a Plan target, so no code and no exception class is added. `MdqValidationError` is the existing shape for a refusal caused by configuration (`grep_docs` reports a disabled tool with it), so the refusal raises that class through the existing `code_for_exception` mapping. `MdqIndexNotReadyError` was considered and rejected: the index is ready, the store is not writable.
- Correction on the store key: the tracker is keyed by the store key `mdq`, which is the `mdq` key of `db.config.CAPACITY_STORE_PATH_KEYS` (`scripts/db/config.py:150-156`). The guard does not read the path map: the map is the store-to-configuration-key correspondence used by the builder, not a lookup the write path needs. `MDQ_STORE_KEY = "mdq"` is the constant the guard reads.
- Correction on wiring: the tracker is read through a keyword-only `capacity` parameter that defaults to `None`, and no Plan row wires a tracker to this module, so the guard admits every write unless the caller supplies the tracker the collector feeds. This is the same shape rows 20, 21, 22, 26 and 27 use.

## Alternatives considered
- Refusing the read paths as well — rejected: AC-4 keeps safe reads available from a consistent index.
- Refusing only `index_paths` and not the scheduled refresh — rejected: both are write paths on the same store.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_service.py`
### Procedure
- Add a guard at the entry of `index_paths` and `refresh_index` that consults the level for the `mdq` store and refuses the write when the level is critical; a `dry_run` request is skipped by the guard, per the placement correction above.
- Keep the guard before the lock acquisition for a write request, so a refusal does not serialize against a running index.
### Method
- The guard reads the level from the tracker through the store key `mdq`, the key `db.config.CAPACITY_STORE_PATH_KEYS` names for this store; the indexing code is unchanged.
- A refusal is reported through the service's existing error path, so the caller sees a failure, not a planned outcome.
### Details
- A refusal does not change `self._is_indexing` or `refresh_in_progress`.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
  - Procedure: add an admission case that asserts index refresh and `index_paths` are refused at critical and that reads stay available.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` reports the new case passing.

## Compatibility considerations
- Correction on the importer count: production fan-in is 8, not 3 (`tools/scan_import_graph.py mcp_servers.mdq.mdq_service`), plus 33 test modules. The guard is additive, but the public signatures do change: a keyword-only `capacity` parameter is added to `index_paths` and `refresh_index`, which is what the other admission rows use. Existing callers keep working because the parameter defaults to `None`.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | Guard added at the entry of index_paths and refresh_index through a keyword-only capacity parameter (default None), store key MDQ_STORE_KEY = mdq. The guard runs before the lock acquisition and skips a dry_run request, so a decision-only path stays available and a refusal never sets _is_indexing. Failure shape is MdqValidationError, the existing configuration-refusal class, because the closed MDQ domain code vocabulary cannot carry a capacity code and no test that pins it is a target. |
| 2 | Add or update tests per Validation plan (companion `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityAdmissionAtTheMdqWritePath added (6 cases): refresh_index and index_paths refused at critical with no state written and refresh_in_progress still False, dry_run still runs the decision-only path, a read still searches, a warning level is not refused, and no tracker refuses nothing. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | test_mdq_incremental_refresh.py reports 50 passed (44 existing unchanged, 6 new); ruff, mypy, check_module_size (25470 B of 32768), check_test_taxonomy, lint-imports (10 kept) and the validation gates pass; generate_reference_table --check reports no drift. Importer count corrected to production fan-in 8. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to scripts/mcp_servers/mdq/mdq_service.py. |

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
