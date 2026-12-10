# Refuse a non-empty database that lacks the domain's primary table before create_schema applies DDL

## Priority
Medium

## Summary
`scripts/db/create_schema.py` fingerprints an existing database before any DDL only when the domain's primary table is present. A file that holds other tables but not that primary table is treated as a fresh database, so the DDL is applied to it and the foreign tables stay in the result. Treat such a file as drifted and refuse it before any write, as the gate already does for a primary table with a different shape.

## Background
- `_refuse_existing_drift` selects the primary table of the domain (`documents`, `sessions`, `tasks`), and returns without a check when that table is absent: "A fresh file (no primary table) returns without a check" (`scripts/db/create_schema.py:42-71`) (Explicit in code). `create_rag_schema`, `create_session_schema`, and `create_workflow_schema` all call it before `_execute_schema_ddl` (`scripts/db/create_schema.py:89-136`).
- Reproduced this cycle on a scratch file containing only the table `unrelated_table`, using the existing test fixture pattern (`_make_db_config`, the vec0-free rag DDL, vec extension load patched out): `create_rag_schema` returned without error, and the file then held `unrelated_table` together with `documents`, `chunks`, and the FTS tables (Operationally observed).
- The gate that follows in the deploy flow does refuse that shape, but after the DDL has run: `deploy/init_db.sh` fingerprints `workflow`, `rag`, and `session` after `create_schema.py` (`deploy/init_db.sh:34`, `:56-` onward), and extra tables are refused by the exact-match comparison (`tests/deploy/test_init_db_schema_gate.py`) (Explicit in code and tests). So the file is mutated first and refused second.
- The module docstring and the existing tests define the gate by the primary-table signal, "the same signal `eventbus/schema.py` keys off `events`", and test only a present primary table with column drift or an extra table (`TestValidateFirstGate`, `tests/db/test_create_schema.py:1366-`). A file with no primary table is not covered (Explicit in tests).
- The shadow-table prefix limitation of `scripts/shared/schema_fingerprint.py` (a table named `{virtual}_x` is dropped from the comparison) is documented as accepted in that module's docstring and is not part of this issue.

## Problem
The validate-first contract says an existing database is checked before any write. A database that is not empty but lacks the primary table escapes the check, receives the schema, and keeps whatever else it held. The refusal then comes from a later gate, after the file was changed.

## Reason for Change
The `create_schema` gate is the only validation that runs before DDL, and the deployment guide says every database is create-only and a mismatching shape is refused and recreated, not migrated. Altering a file that should have been refused weakens that guarantee. No data is lost in the reproduced case, which keeps the priority at Medium.

## Implementation Intent
Classify an existing file by what it contains rather than by one table: a database with no user tables is fresh, and a database with user tables is existing and must equal the canonical shape. Apply it to all three domains through the same helper. Keep the exact-match fingerprint, the archive-and-recreate policy, and the error text shape.

## Target Files or Areas
- `scripts/db/create_schema.py`
- `tests/db/test_create_schema.py`

## Required Changes
- Change the existing-database test in `_refuse_existing_drift` so that any user table, excluding SQLite internal tables, marks the file as existing and sends it to the fingerprint comparison.
- Add tests for each of the three domains: a file with only an unrelated table is refused unchanged, and an empty file or a nonexistent path is still created.
- Confirm that a database created by this module in the vector-disabled and vector-enabled session modes still passes.
- Re-run the deploy script tests that exercise `create_schema.py` and the schema gate.

## Constraints
- The fingerprint comparison, the refusal message shape (`{label}.{table}: ...`), and the no-write refusal stay unchanged; the file is left exactly as it was.
- No migration, no silent repair, and no deletion of the foreign table.
- SQLite internal tables (`sqlite_sequence`, `sqlite_stat*`) do not count as user tables.
- `scripts/db/` import-layer contract unchanged; `scripts/db/create_schema.py` stays within the module size gate.

## Acceptance Criteria
- `create_rag_schema`, `create_session_schema`, and `create_workflow_schema` each raise `RuntimeError` for a file that holds only an unrelated table, and the file is byte-for-byte unchanged after the refusal.
- An empty database file and a nonexistent path are still initialized as before.
- The new tests fail before the change and pass after it.
- `uv run pytest tests/db/test_create_schema.py tests/deploy -q` passes with no existing assertion changed.

## Testing Expectations
- Unit tests per domain with `tmp_path` files and the existing patches, in `tests/db/test_create_schema.py`.
- Mutation check: restore the primary-table-only test and confirm the new tests fail.
- `uv run python tools/run_validation_gates.py --full`.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` already says a database whose shape does not match is refused; no change unless the wording names the primary-table signal. No ADR change.

## Out of Scope
- The shadow-table prefix limitation in `scripts/shared/schema_fingerprint.py`.
- EventBus initialization ownership (`issues/20261210-095436_dbinit001_eventbus-db-init-owner.md`).
- Recovery staging and verification.
- Any change to the canonical DDL or the fingerprint algorithm.

## Dependencies
- N/A: none. Independent of the sibling deployment issues; re-verify the line numbers against current source before editing.

## Unresolved Questions
- Whether a file that holds only views or triggers counts as existing (`不明`; the reproduced case used a table, views and triggers were not tried).
- Whether `mdq.sqlite` and the audit store need the same rule (`Needs confirmation`; this module handles three domains, the others have their own creation paths).
- Whether the maintainer wants the stricter rule at all or accepts the later gate as the refusal point (`不明`; the docstring defines the fresh-file case explicitly).

## AI Implementation Instruction
Reproduce with a failing test for each domain before changing the helper. Keep the diff to the two target files. Do not change fingerprint logic, DDL, or messages. Do not delete or repair the foreign table. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095507
- **Related target files**: `scripts/db/create_schema.py`, `tests/db/test_create_schema.py`
