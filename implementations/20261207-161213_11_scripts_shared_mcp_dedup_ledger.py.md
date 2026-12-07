## Goal
Persist the terminal write outcome in the existing `result_code` column on a completed row, so the ledger records the outcome rather than leaving the column for the failed path only (REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One storage module. No DDL change, no fingerprint change, no new column.

## Assumptions
- `record_completed` does not write `result_code`: the UPDATE lists `snapshot_json`, `updated_epoch`, `result_json`, `result_sha256`, `result_size_bytes`, `result_class`, `external_ref`, and `lease_expires_epoch` only (`scripts/shared/mcp_dedup_ledger.py:76-82`), and the method signature has no outcome parameter (`:54-60`).
- `record_failed` already writes the value the caller passes (`scripts/shared/mcp_dedup_ledger.py:100-140`); what changes is what the caller passes, which is row 10.
- The column exists in the canonical DDL (`scripts/shared/mcp_dedup_schema.py:64`), and the column inventory is pinned by `tests/shared/test_mcp_dedup_identity.py:239-246` plus the pre-change-shape refusal at `:236`; both must keep passing, so no migration is added.
- The outcome must not enter `result_json`, because `classify_result()` hashes that payload for the replay identity (`scripts/shared/mcp_dedup_rows.py` reference row); `result_code` is the carrier for the outcome, which is why no payload change is made here.
- No new outcome value can become an acquisition status without a schema change (`scripts/shared/mcp_dedup_schema.py:25-35`), so the completed row keeps `status='completed'` and the outcome travels in `result_code` (row 12 reads it).
- Plan row 25 is this row's companion.

## Design decisions
- The completed row writes the outcome through the existing column instead of adding a column: the documented semantics are that `result_code` carries the outcome on a completed row and the code on a failed row (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:261-271`, written by row 33).
- The outcome is added as an explicit argument with an empty default, so a call that classified no outcome keeps writing `NULL` and the pinned assertion for that case stays honest.
- `result_class` stays one of the documented classes; `replay_unavailable` remains the failed-row class, so the storage classification rules are not redefined here.

## Alternatives considered
- Store the outcome in `result_json`: rejected, because the payload is the replay identity and hashing an outcome would change the stored-result fingerprint.
- Add a new column: rejected, because the canonical DDL and the pinned column inventory define the storage shape, and REQ-012 says no DDL change.

## Implementation
### Target file
`scripts/shared/mcp_dedup_ledger.py`
### Procedure
1. Add the outcome parameter to `record_completed` (`scripts/shared/mcp_dedup_ledger.py:54-60`) with an empty default.
2. Include `result_code=?` in the completed-row UPDATE (`:76-82`) and bind the outcome value, keeping every other column and the `WHERE` clause identical.
3. Leave `record_failed` unchanged (`:100-140`); the value it writes becomes a registry code through row 10.

### Method
One column in an existing UPDATE and one parameter; no schema, no migration, no read-path change.

### Details
- The read path already exposes the column (`scripts/shared/mcp_dedup_rows.py:66`, `:104`), so row 12 can read the persisted outcome without a change here.
- The completed-row write stays inside the same owned-lease transaction, so the lease and ownership conditions are unchanged.

### Companion test files
- `tests/shared/test_mcp_dedup.py` (Plan row 25)
  - Procedure: change the completed-row assertion at `tests/shared/test_mcp_dedup.py:947` (`row.result_code is None`) to the persisted outcome for a completed row that classified one, and keep the empty-outcome case asserting `NULL`. Add the case that the failed row stores a registry code rather than a class name, following the existing shape at `tests/shared/test_mcp_dedup.py:983-989`.
  - Validation: `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_identity.py -q`.

## Compatibility considerations
- `tests/shared/test_mcp_dedup_identity.py` pins the column inventory and refuses a pre-change shape; it must pass unchanged (`rules/toolchain.md` predictable fallout).
- `tests/shared/test_mcp_dedup.py` is a baseline unclassified entry (`tools/test_taxonomy_baseline.txt:210`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`), so no taxonomy marker change is claimed.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The persisted outcome is the evidence a later replay decision reads; a completed row that recorded `ok` instead of a partially applied outcome is what allows an unsafe automatic replay (Reason for Change, AC-10).

## Rollback considerations
N/A: revert the commit; rows 10 and 12 read the value written here, so the rollback is the whole release unit. No stored row is rewritten by the rollback.

## Validation plan
- `uv run ruff check scripts/shared/mcp_dedup_ledger.py`, `uv run mypy scripts/shared/mcp_dedup_ledger.py`.
- `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_identity.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- A completed row stores the write outcome in `result_code`, a failed row stores a registry code, and the pinned column inventory is unchanged (REQ-012, AC-4, AC-10).

## Out of Scope
- The value the caller passes (rows 4, 10).
- The documented column semantics (row 33).
- The DDL and the acquisition-status vocabulary (`scripts/shared/mcp_dedup_schema.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion is Plan row 25. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 33 of the Plan. |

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
- **Requirement ID**: REQ-012
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/shared/mcp_dedup_ledger.py`, `tests/shared/test_mcp_dedup.py`
