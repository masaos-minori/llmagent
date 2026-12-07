## Goal
- Name the new audit table in the DB-separation tool's table inventory, so the canonical DDL shape row 1 adds is accepted by the gate and by its live-repository test (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- `tools/check_db_separation.py`: one name added to `TABLE_OWNERSHIP["audit"]`. The checker's parsing, the path-key scan, the sqlite-vec scope, and the `store_meta` multiplicity mapping are not changed.

- `tests/tools/test_check_db_separation.py` is not modified: `test_live_repository_has_no_violations` reads the live DDL and is the test that proves the inventory agrees.

## Assumptions
- `TABLE_OWNERSHIP` is a hardcoded `frozenset` per database (lines 108-116); no configuration file drives it, so the inventory can only be corrected in this file.
- `audit_retention_anchors` is an ordinary table, not a sqlite-vec virtual table, so `VEC_TABLES["audit"]` stays as it is.
- The table is owned by `audit.sqlite` only, so the `store_meta` multiplicity mapping (line 136) is not extended.

## Design decisions
- Add the name to the audit `frozenset` in the position the existing entries follow (statement order of the canonical DDL: after `audit_retention_state`), so the set reads as the DDL reads.
- No new check is added: the existing table-ownership check already reports a DDL table that is not in the inventory.

## Alternatives considered
- Read the inventory from a configuration file: rejected, the inventory is the enforcement point of ADR-008 and a data file would let a table be created in a database it does not own.

## Implementation
### Target file
`tools/check_db_separation.py`
### Procedure
- `TABLE_OWNERSHIP["audit"]`: add `audit_retention_anchors` (new) after `audit_retention_state` (line 112).
- Nothing else in the file changes.
### Method
- `_CREATE_RE` parses each `CREATE TABLE` statement from the canonical DDL and compares the name with `TABLE_OWNERSHIP`; adding the name is the whole change. `run_checks()` and `check_table_ownership()` are not touched.
### Details
- The module docstring needs no change: it states the inventory rule generically.

## Compatibility considerations
- This row is the fallout amendment of 2026-12-07 recorded in the Plan's `Freeze status` line; it was added because row 1's DDL change fails `check_db_separation.py` and `tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`.
- `tools/run_validation_gates.py` reports `check_db_separation.py` as a `Not available` row for this file (it is triggered by a DDL change, not by a changed `tools/*.py`), so the checker is run by hand per `rules/tool-gates.md`.
- A changed `tools/*.py` file follows `routing.md` "Adding a new tool": `uv run mypy` with the file path.

## Security considerations
- No access path changes; the change is an inventory name.

## Rollback considerations
- Revert the commit; the inventory returns to five audit tables and the DDL row that adds the table must be reverted with it.

## Validation plan
- `uv run python tools/check_db_separation.py` — exit 0 after row 1's table is in the DDL; before row 1 lands this run also exits 0, so the ordering is recorded in the Execution Status Notes.
- `uv run pytest tests/tools/test_check_db_separation.py -q` — passes, including `test_live_repository_has_no_violations`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file.

## Completion criteria
- The audit inventory names the new table, the checker exits 0 against the DDL that creates it, and the live-repository test passes (AC-5).

## Out of Scope
- `scripts/audit_store/ddl.py` (row 1), the generated manifest (row 3), and the docs rows that describe the shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Owner decision of 2026-12-07: run this cycle before row 1, because row 1's validation gate cannot pass without the inventory name. Added `audit_retention_anchors` to `TABLE_OWNERSHIP["audit"]` after `audit_retention_state`. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change: `test_live_repository_has_no_violations` is the guard that proves the inventory agrees. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format/check and mypy pass; `check_db_separation.py` exits 0 after row 1's DDL landed; `tests/tools/test_check_db_separation.py` 22 passed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Inventory name only; no docs row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `tools/check_db_separation.py` was not a target row of the Plan; the Plan was archived, so `amend_plan.py` refused it until the owner decided to move it back to `plans/` and amend it as fallout | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (the canonical audit shape and the inventory that checks it agree)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `tools/check_db_separation.py`
