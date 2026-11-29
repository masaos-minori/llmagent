## Goal

Add the two retention tables approved under `AAL-042` to the EventBus DDL and correct the three stale retention comments (REQ-001 registry and maintenance state, REQ-005 comment truthfulness).

## Scope
**Release unit**: retention-core

- Adds `retention_participants` (new) and `retention_state` (new) to `scripts/eventbus/schema.sql` (Plan row 1).
- Corrects the retention comments at `schema.sql:3,24,49`.

## Assumptions

- The `AAL-042` approval recorded 2026-11-29 (`governance_03` AAL-042 entry) fixes the table shape; this document implements exactly that shape.
- Tables are added only: no existing table, column, or index is touched, so every `tests/eventbus/` test (each builds a fresh database from this DDL) stays green.

## Design decisions

- `retention_participants` (new): `consumer_id TEXT PRIMARY KEY`, `status TEXT NOT NULL CHECK (status IN ('active','decommissioned'))`, `registered_at TEXT NOT NULL`, `updated_at TEXT NOT NULL` (EventBus-generated ISO-8601 timestamps, same convention as the existing `dlq_at`-style columns).
- `retention_state` (new): single-row table (`id INTEGER PRIMARY KEY CHECK (id = 1)`) with `earliest_available_seq INTEGER NOT NULL DEFAULT 0`, `legal_hold INTEGER NOT NULL DEFAULT 0`, `last_retention_result TEXT`, `last_retention_at TEXT`. Default 0 is the no-purge floor (Plan Assumption); default 0 treats an unset legal hold as absent (UNK-02 resolution).

## Alternatives considered

- Registry as a JSON file next to the database: rejected — the approved model is a persisted registry inside `eventbus.sqlite` so registration commits atomically with the ACK transaction (document 26).
- Reusing `consumer_offsets` rows as the participant registry: rejected — offset lifecycle (resume position) differs from participant lifecycle (retention eligibility, decommission), and mixing them couples two REQ-002 blockers.

## Implementation
### Target file
`scripts/eventbus/schema.sql`

### Procedure

- After the final `dlq_outbox` status index (file ends at `schema.sql:66`), append the two `CREATE TABLE` statements above.
- Replace each "Retention: no row is deleted automatically; growth is an accepted risk" comment at `:3`, `:24`, `:49` with text stating that automatic cleanup was an implementation gap (not accepted design — ADR-008 Decision Detail 23 accepts no unbounded growth) and that state-aware retention is defined by ADR-006 and implemented by `scripts/eventbus/retention.py` (document 04).

### Method

- DDL-only change. `scripts/eventbus/schema.py` `_init_schema` derives the expected fingerprint from this file at runtime, so no pinned fingerprint constant exists to update.

### Details

- No foreign keys from the new tables to `events`: `retention_participants` (new) is keyed by `consumer_id`; `retention_state` (new) is standalone. The existing `dlq_outbox.event_id REFERENCES events` (`schema.sql:52`) stays unchanged; purge delete order is the retention engine's concern, not the DDL's.
- No new indexes in this row; eligibility queries run over tables sized by the retention itself.

## Compatibility considerations

- Existing deployed `eventbus.sqlite` databases are refused at startup by the fingerprint gate (`scripts/shared/schema_fingerprint.py` archive-and-recreate refusal); the operational step is documented by document 16.
- The canonical table inventory in `tools/check_db_separation.py` must move in the same commit or the ADR-008 gate reports the new tables as unregistered (document 33).

## Security considerations

- No endpoint or token surface is touched. `legal_hold` (new) is operator-set maintenance data; who may set it is an ownership rule recorded in the AAL-042 approval, not a DDL concern.

## Rollback considerations

- Revert this commit restores the old fingerprint; a database already created from the new DDL is then refused, so rollback on a deployed host means restoring the archived database file (document 16 records the archive step).

## Validation plan

- Scratch-database recipe (`rules/persisted-schema-change.md`): fresh database from the new DDL matches the runtime fingerprint; an old-shape database is refused byte-identical; a recreated database is accepted. The migration-runner/registry files that recipe cites were removed (compatrm004, adrrev005): the current mechanism is fingerprint refusal only — apply the recipe through `shared.schema_fingerprint.assert_matches` (`scripts/eventbus/schema.py::_init_schema`, `scripts/eventbus/db_tools.py ensure`).
- `uv run pytest tests/eventbus/test_eventbus_schema_version.py tests/eventbus/test_eventbus_db_migration.py -q`
- `uv run python tools/check_db_separation.py` (after document 33 lands in the same commit).

## Completion criteria

- AC-1: a fresh database created from `schema.sql` contains both new tables and matches the runtime fingerprint; retention stays disabled by config default.
- AC-5: no comment or claim in this file still describes unbounded growth as accepted design.

## Out of Scope

- The purge/registry engine (`scripts/eventbus/retention.py`, document 04), the registration transaction (document 26), and the gate inventory update (document 33).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the scratch-database recipe and the schema tests in the Validation plan | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-001` (approved retention tables), `REQ-005` (truthful schema comments)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/schema.sql`
