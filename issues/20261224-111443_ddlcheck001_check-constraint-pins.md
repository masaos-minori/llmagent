# Schema CHECK constraints exist in four DDL owners and only one store's vocabulary is pinned

## Priority
Medium

## Summary
Extend the existing CHECK-violation test pattern to the schema constraints that no violation attempt
reaches.

## Background
`CHECK` clauses at HEAD `1ccb5881b` (`rg -c -F 'CHECK (' scripts/db/schema_sql.py
scripts/eventbus/schema.sql scripts/audit_store/ddl.py scripts/shared/mcp_dedup_schema.py`):
`scripts/db/schema_sql.py` 13, `scripts/eventbus/schema.sql` 3, `scripts/audit_store/ddl.py` 2,
`scripts/shared/mcp_dedup_schema.py` 1 — four DDL owners, 19 clauses. `scripts/eventbus/retention.py`
is not one of them: its only `CHECK` hit is the line 38 comment, which describes the clause that
lives in `scripts/eventbus/schema.sql:80`. One store's vocabulary is pinned by real violation
attempts:
`tests/db/test_create_schema.py` holds 9 `pytest.raises(sqlite3.IntegrityError)` attempts and includes
`test_tasks_rejects_out_of_vocabulary_insert` (line 719), `test_tasks_rejects_out_of_vocabulary_update`
(line 724), `test_attempts_rejects_out_of_vocabulary_insert` (line 734), and
`test_attempts_rejects_out_of_vocabulary_update` (line 739), which insert and update values outside
the `tasks.status` and `attempts.status` CHECK vocabularies.

## Problem
The other constraints are never violated by a test, so nothing proves SQLite enforces them in this
repository's stores or that the DDL the tests build is the DDL production builds. `rg -c -F
'CHECK constraint failed' tests/` reports nothing. The unpinned shapes include:
`documents.lang IN ('ja', 'en')` and the `chunks` guards (`chunk_index >= 0`, `chunk_type IN
('text','code')`, `length(content) > 0`) in `scripts/db/schema_sql.py`; the episodic vocabulary and
range guards (`event_type`, `resolution_state`, `recurrence >= 1`, the `importance` range,
`relation_type`) whose values are substituted from Python constants
(`EVENT_TYPE_VALUES`, `RESOLUTION_STATE_VALUES`, `RELATION_TYPE_VALUES` at
`scripts/db/schema_sql.py:208-210`); `attempts.owner_id` non-empty; the workflow idempotency `state`
vocabulary; `scripts/eventbus/schema.sql`'s `dlq_outbox.status` (line 55), `retention_participants.status`
(line 71), and
`retention_state.id = 1`; `scripts/audit_store/ddl.py`'s two `id = 1` singleton guards (lines 68 and
90); and `scripts/shared/mcp_dedup_schema.py`'s `dedup_call_state.status` vocabulary (line 56). The
eventbus test directory holds 9 `sqlite3.IntegrityError` references across three modules
(`test_eventbus_crash_ack.py:232`, `:240`, `test_eventbus_requeue_edge_cases.py:443`, `:448`, `:517`,
`:524`, `test_eventbus_concurrent.py:289`, `:298`, `:333`) and `tests/audit_store/test_ddl.py` holds 3
attempt pins (lines 66, 98, 106); every one of them is an injected error or a unique-key,
foreign-key, or NOT NULL violation, not a CHECK violation.

## Reason for Change
A CHECK clause is the last line of defense when a Python-side validator is bypassed by a direct
write, and a constraint that no violation attempt reaches is also a constraint a DDL refactor can
silently drop. Several of these vocabularies are also asserted by Python validators, so the pins are
what proves the two layers agree.

## Implementation Intent
Follow the pattern `tests/db/test_create_schema.py` already uses: build the store from the canonical
DDL builder, attempt one violating insert and one violating update per constraint family, and assert
`sqlite3.IntegrityError` plus the unchanged row after the refused update. Prefer one test per
constraint family over one test per clause, and skip a constraint only when the issue records that
the Python layer alone owns it.

## Target Files or Areas
- `tests/db/test_create_schema.py` (the pattern and the session/workflow store pins)
- `tests/eventbus/`, `tests/audit_store/test_ddl.py`, `tests/shared/`
- `scripts/db/schema_sql.py`, `scripts/eventbus/schema.sql`, `scripts/audit_store/ddl.py`,
  `scripts/shared/mcp_dedup_schema.py` (read only)

## Required Changes
- Add violation pins for the session-store vocabulary and range guards built from
  `build_session_schema_sql`.
- Add violation pins for the eventbus `dlq_outbox.status`, `retention_participants.status`, and
  `retention_state` singleton constraints, built from the eventbus schema the tests already load.
- Add violation pins for the two `audit_store` `id = 1` singleton guards.
- Add a violation pin for the `dedup_call_state.status` vocabulary.
- Record, per skipped constraint, which layer owns the invariant.

## Constraints
- Pins must build schemas through the production DDL builders, not through a test-local `CREATE TABLE`
  copy; a copied DDL pins the copy, not the store.
- `tests/` already carries inline DDL copies in several modules; reusing them is out of scope here
  and must not be mistaken for coverage of the canonical DDL.
- The `dedup_call_state.status` `pending` row-state question is owned by the call-state contract
  (`implementations/done/20261211-012253_02_scripts_shared_mcp_dedup_schema.py.md`); pin enforcement
  of the vocabulary as written, and do not settle that gap.
- No production DDL change in this issue.

## Acceptance Criteria
- Each constraint family listed in `Required Changes` has at least one violating-insert pin and one
  violating-update or refused-singleton pin.
- Every new pin builds its schema through the production DDL builder, verified by reading the
  fixture.
- `uv run pytest tests/db tests/eventbus tests/audit_store tests/shared -q` and the full filtered run
  pass.

## Testing Expectations
- Unit pins per store, each proven to fail when its CHECK clause is removed locally.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`.
- No `scripts/` change, so coverage and diff-cover are not required.

## Documentation Impact
Record which layer (DDL, Python validator, or both) owns each vocabulary in the store's own
documentation only where that documentation already lists constraints; do not create a new
constraint inventory document.

## Out of Scope
- Adding, removing, or renaming a CHECK clause or any vocabulary member.
- Consolidating test-local DDL copies into shared fixtures.
- The workflow store's `tasks`/`attempts` pins, which already exist.

## Dependencies
None.

## Unresolved Questions
- For the episodic vocabulary guards, is the intended invariant "the DB refuses a bad value" or
  "the Python layer never lets one reach the DB"? Pins for both may be redundant; the Plan should
  pick the owner.
- Should the pins assert the message text `CHECK constraint failed`, which is locale- and
  version-sensitive, or only the exception type?

## AI Implementation Instruction
Use the canonical DDL builders in every new fixture. Keep one violating value per pin. Prove each pin
fails by removing the clause locally, then restore it.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111443
- **Related target files**: `tests/db/test_create_schema.py`, `tests/eventbus`, `tests/audit_store/test_ddl.py`, `tests/shared`, `scripts/db/schema_sql.py`, `scripts/eventbus/schema.sql`, `scripts/audit_store/ddl.py`, `scripts/shared/mcp_dedup_schema.py`
