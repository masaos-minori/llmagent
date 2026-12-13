## Goal
- Move the query pins to the 19-field projection, add `idempotency_key_hash` to the pinned whitelist, and
  cover the hash filter with a run test (REQ-001; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the projection pins, the whitelist pin, the `outcome` assertion, and one new test in
  `tests/audit_store/test_maintenance_query.py`.
- Out of scope: the period, cap, and refusal tests.

## Assumptions
- One existing assertion in `tests/audit_store/test_maintenance_query.py` at line 293 contradicts REQ-001: it
  asserts `"outcome" not in row` with the comment that `outcome` is a filter column only. It must be replaced,
  not kept (Plan row 4 corrected in Step 3a).

## Design decisions
- Keep the pins as exact-value assertions (`set(...) == ...`, `len(...) == 19`), because their purpose is to fail
  when the projection and the reply contract drift apart.

## Alternatives considered
- N/A: pin-only change plus one added case.

## Implementation
### Target file
`tests/audit_store/test_maintenance_query.py`

### Procedure
- Change the count pin at line 107 from 17 to 19; the set equality at line 106 already follows row 1.
- Add `"idempotency_key_hash"` to the pinned whitelist literal starting at line 133.
- Replace the `outcome`-exclusion assertion at line 293 with an assertion that the run's row carries `outcome`
  and `write_outcome`.
- Add `test_filter_on_the_call_key_hash_returns_the_rows_for_one_call` (new) in the run test class: seed two
  events with different `idempotency_key_hash`, run with `filter_column="idempotency_key_hash"`, and assert only
  the matching row is returned and that the filter value is passed as a bound parameter.

### Method
- Reuse the module's existing fixtures (`_request`, `_config`, `_record`, `EMITTED`) rather than a new fixture,
  so the appended `maintenance_op` record assertions stay in one place.

### Details
- The export projection assertion at line 121 stays unchanged in form; it follows the enlarged projection by
  derivation.

## Compatibility considerations
- `tests/audit_store/test_maintenance_export.py` line 149 and `tests/audit_store/test_writer_server.py` line 807
  read the field set and need no change; run them to confirm.

## Security considerations
- The new test keeps the bound-parameter assertion, which is the injection guard for the filter value.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_query.py -v`
- `uv run pytest tests/audit_store/test_maintenance_export.py tests/audit_store/test_writer_server.py tests/integration/test_audit_maintenance_roundtrip.py -q`
- `uv run ruff format --check tests/audit_store/test_maintenance_query.py`, `uv run ruff check tests/audit_store/test_maintenance_query.py`, `uv run mypy tests/audit_store`

## Completion criteria
- The projection pin is 19 fields, the whitelist pin includes `idempotency_key_hash`, the `outcome`-exclusion
  assertion is gone, and the hash-filter test passes.

## Out of Scope
- A test that measures the reply frame size (row 3 owns it).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the projection, whitelist, and `outcome` pins | Completed | 20261213-090517 | 20261213-090517 | Files: tests/audit_store/test_maintenance_query.py. Count pin 17 to 19, whitelist pin gained idempotency_key_hash, the outcome-exclusion assertion was replaced by assertions that the run row carries outcome and write_outcome. The helper _event gained keyword-only arguments outcome, write_outcome and idempotency_key_hash with the previous defaults, so the new case can seed two different hashes without a new fixture. |
| 2 | Add the filter-by-hash test | Completed | 20261213-090517 | 20261213-090517 | Files: tests/audit_store/test_maintenance_query.py. New test test_filter_on_the_call_key_hash_returns_the_rows_for_one_call seeds two events with different hashes, filters on idempotency_key_hash, and asserts only the matching row is returned, that the hash is not a reply field, and that the statement keeps the value as a bound parameter. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Verification at revision 9346491e3a82: structure and stale-reference checks clean, evidence freshness unchanged 4 changed 0. Targeted runs: this module 19 passed; test_maintenance_export.py, test_writer_server.py and tests/integration/test_audit_maintenance_roundtrip.py 87 passed, confirming the Compatibility note that the derived consumers need no change. ruff format and check Pass. mypy on the changed file Pass; the 23 findings under tests/audit_store are in modules this row did not change. End-of-batch full suite with coverage and diff-cover still pending, so the row stays In Progress per Batch mode plan batch. |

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
- **Requirement ID**: `REQ-001` (query filter and reply fields)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `tests/audit_store/test_maintenance_query.py`
