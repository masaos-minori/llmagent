# Name the audit store authorizer action codes from sqlite3 constants

## Priority
Medium

## Summary
Replace the hand-written `SQLITE_*` action numbers of both audit authorizers with the `sqlite3.SQLITE_*` constants, keeping every allow/deny decision.

## Background
ADR-018 relies on the runtime authorizer as the append-only enforcement point (`scripts/audit_store/store.py` module docstring). Values below were checked with `python -c` against the `sqlite3` module constants on 2026-12-25.

## Problem
Most names in `scripts/audit_store/store.py:41-66` do not match their value:
- `_AUTH_DELETE = 8` is `SQLITE_CREATE_VIEW`; `DELETE` is 9.
- `_AUTH_UPDATE = 22` is `SQLITE_TRANSACTION`; `_AUTH_REINDEX = 23` is `SQLITE_UPDATE`.
- `_AUTH_SELECT = 20` is `SQLITE_READ`; `_AUTH_TRANSACTION = 21` is `SQLITE_SELECT`; `_AUTH_READ = 31` is `SQLITE_FUNCTION`.

The comment in `_authorizer` (`store.py:159`) explains the mismatch as CPython reporting BEGIN under the UPDATE code and upsert under REINDEX. Both statements are wrong. `maintenance_store.py:26-44` documents an "offset" and mislabels 21 (`SELECT`) as `AUTH_STATEMENT_START` and 31 (`FUNCTION`) as `AUTH_UNSCOPED`.

`_DENIED_ACTIONS` (`store.py:70`) has no effect in the normal case because the authorizer already denies by default. The decisions come out right by coincidence.

## Reason for Change
A security boundary whose names and comments describe other actions cannot be reviewed or changed safely.

## Implementation Intent
Write the runtime authorizer as an explicit allow-list on `sqlite3.SQLITE_*` constants with default deny, and use the same constants in the maintenance grant map.

## Target Files or Areas
- `scripts/audit_store/store.py`
- `scripts/audit_store/maintenance_store.py`
- `tests/audit_store/test_store.py`, `tests/audit_store/test_maintenance_store.py`

## Required Changes
- First add a characterization test that records `_authorizer` and `maintenance_authorizer` results for every action code 0-33 against the table arguments `None`, each audit table, `store_meta`, `BEGIN`, `COMMIT`, `ROLLBACK`, and an unrelated name.
- Delete the private `_AUTH_*` constants and `_DENIED_ACTIONS`.
- Allow `BEGIN`/`COMMIT`/`ROLLBACK` only when the code is `sqlite3.SQLITE_TRANSACTION`. Without this condition, removing the denied set would allow DDL on an object named `BEGIN`.
- Allow `UPDATE` on `audit_stream_heads` only, `INSERT` on `audit_events` and `audit_stream_heads`, and `SELECT`, `READ`, `FUNCTION`, `PRAGMA`.
- In `maintenance_store.py`, use the `sqlite3` constants, name the pass-through codes correctly, remove the DDL code constants that only the constant-comparison test reads, and replace the offset comment.
- Replace the constant-comparison test in `test_maintenance_store.py` with behavior assertions.

## Constraints
- No statement that is denied today may become allowed.
- The only permitted decision change is stricter: codes other than `TRANSACTION` with a table argument of `BEGIN`/`COMMIT`/`ROLLBACK` become denied.
- The grant sets of the maintenance connection are unchanged.

## Acceptance Criteria
- No numeric SQLite action code literal remains in either module.
- The characterization test shows identical decisions, apart from the stricter case named under Constraints.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/audit_store`.

## Documentation Impact
N/A: `docs/41_db/db_10_audit_store.md` describes the behavior (DDL, `DELETE`, `UPDATE` denied), which does not change.

## Out of Scope
Schema, grants, pragmas, and the connection lifecycle.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Write the characterization test against the current code before editing either authorizer.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165432
- **Related target files**: scripts/audit_store/store.py, scripts/audit_store/maintenance_store.py

## Verification (adversarial, 2026-12-25)
- Confirmed: the `_AUTH_*` names do not match their values (`sqlite3` constants, Python 3.14.10 / SQLite 3.53.4).
- Refuted in part: restricting `BEGIN`/`COMMIT`/`ROLLBACK` to `SQLITE_TRANSACTION` is not only a DDL tightening. `SQLITE_SAVEPOINT` passes `BEGIN`/`ROLLBACK` as its argument, so `SAVEPOINT` and `ROLLBACK TO` would become denied. `TRANSACTION` with `audit_stream_heads` would also change.
- Owner decision (the batch requires identical decisions): the stricter case is NOT implemented. Decisions stay identical for every action code, so the runtime deny set and the transaction-verb rule are kept, expressed with `sqlite3` constants. This replaces the Required Changes bullets that delete `_DENIED_ACTIONS` and restrict the verbs.
- Follow-up (not done): the verb rule also admits e.g. `ATTACH` of a file named `BEGIN` and `INSERT` into a table named `BEGIN`.
