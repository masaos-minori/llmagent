## Goal
Remove `resolve_incoming` and `_incoming_decision` from `ETagManager` without changing `is_stale_incoming` (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the change to `scripts/rag/ingestion/etag_manager.py` and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- No production caller exists: `rg -n "resolve_incoming" scripts` shows only this file. Repeat the search before deleting.
- `_incoming_decision` is called only by `resolve_incoming`.

## Design decisions
- Delete both methods; keep `read_stored_freshness`, `StoredFreshness`, `_parse_incoming`, and `_is_stale_update`.
- Move the validation contract wording into the `is_stale_incoming` docstring, since it currently refers to the removed method.

## Alternatives considered
Keeping the method for future use was rejected: it has no caller and the commit path cannot use it after deleting the row.

## Implementation
### Target file
`scripts/rag/ingestion/etag_manager.py`

### Procedure
Delete `resolve_incoming` (line 65) and `_incoming_decision` (line 134), then edit the docstrings of the class and `is_stale_incoming`.

### Method
Delete methods and edit docstrings. No new code.

### Details
- Class docstring: remove the sentence saying `resolve_incoming` has no production caller.
- `is_stale_incoming` docstring: state directly that an empty `new_fetched_at` raises ValueError and unparseable timestamps raise the two timestamp errors before any skip decision.
- Incoming validation order stays: empty check and parse happen before the read.

### Companion test files
- `tests/rag/ingestion/test_ingester_etag_guard.py`
  - Procedure: delete the return-value tests of `resolve_incoming` (from `test_stale_incoming_keeps_stored_values` through `test_resolve_malformed_stored_raises_stored_subclass`), which `is_stale_incoming` cases already cover; drop the `resolve_incoming` call in `test_the_guard_never_writes`; update the module and class docstrings.
  - Validation: `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py` passes.
- `tests/rag/ingestion/test_ingestion_freshness.py`
  - Procedure: delete `test_resolve_incoming_cannot_see_a_deleted_stored_row`; in `TestFreshnessReadCounts` assert `is_stale_incoming` instead (stale: True with one read; fresh: False; both validators absent: False with zero reads; missing row: False), retarget `test_malformed_incoming_performs_zero_reads`, and rename the stale test and docstrings that name the removed method.
  - Validation: `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py` passes.

## Compatibility considerations
The removed method is public by name but has no caller in this repository; no runtime behavior changes.

## Security considerations
N/A: no input, credential, or permission handling changes.

## Rollback considerations
Revert the commit; no data or schema is involved.

## Validation plan
- `rg -n "resolve_incoming|_incoming_decision" scripts tests` returns no match.
- `uv run pytest tests/rag/ingestion -n logical` passes.
- `uv run mypy --no-namespace-packages` and `uv run ruff check scripts/ tests/` pass.
- `PYTHONPATH=scripts uv run lint-imports` keeps all contracts.
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` passes after a coverage run.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- Both methods and every reference to them in code and tests are gone.
- Invalid-timestamp, no-write, and read-count cases remain on `is_stale_incoming`.

## Out of Scope
- The freshness decision, persisted values, and `document_manager.py`.
- Deployment: hand off to `skills/deploy/SKILL.md` after commit and push; the user decides.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261224-162530 | 20261224-163710 | Files: scripts/rag/ingestion/etag_manager.py, tests/rag/ingestion/test_ingester_etag_guard.py, tests/rag/ingestion/test_ingestion_freshness.py; stale detection clean |
| 2 | Update the companion tests | Completed | 20261224-163710 | 20261224-163710 | 666 tests under tests/rag/ingestion passed; 10 resolve_incoming tests removed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-163710 | 20261224-163710 | ruff, mypy, lint-imports, bandit, full suite, diff-cover passed; post-implementation detect_stale_references mismatches are the removed symbols |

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
- **Requirement ID**: `REQ-001`, `REQ-002`: delete the unused method and its private helper, keeping the guard and its test coverage.
- **Source issue**: issues/20261224-154127_etag001_remove-unused-resolve-incoming.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-155327_etag001_remove-unused-resolve-incoming.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-160758
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`
