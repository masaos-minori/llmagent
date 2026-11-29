## Goal

Add the two new EventBus tables to the canonical table-ownership inventory so the DB-separation
gate accepts the new schema (REQ-001; AC-1, AC-8).

## Scope
**Release unit**: retention-core

- Updates `tools/check_db_separation.py` (Plan row 33).

## Assumptions

- The gate reads the EventBus DDL straight from `scripts/eventbus/schema.sql` (`:151-:153`), so the
  inventory and the DDL must land in the same commit: an inventory that lags the DDL makes the gate
  report every new table as unowned (`:185`).
- The two tables are plain tables (no `vec0` virtual table), so the `VEC_TABLES` map (`:99`) is not
  touched.

## Design decisions

- Data-only change to `TABLE_OWNERSHIP` (`:61`): add `retention_participants` and `retention_state`
  to the `eventbus` frozenset (`:83-:90`) and nothing else.
- No new check logic: the existing placement, cross-DB `REFERENCES`, path, and sqlite-vec checks
  already cover a newly named table.

## Alternatives considered

- Deriving the inventory from the DDL instead of the literal set — rejected: the literal set is what
  detects a table created in the wrong database's DDL, which a derived inventory cannot report.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure

- Extend the `"eventbus"` entry of `TABLE_OWNERSHIP` (`:83-:90`) with the two new table names,
  keeping the entry's one-name-per-line style.

### Method

- Two entries in one frozenset; no logic changes.

### Details

- The cross-DB foreign-key check inspects `REFERENCES` targets against each database's created and
  expected tables (`:195-:198`), so the new tables must be named before `scripts/eventbus/retention.py`
  (document 04) adds queries that join them.
- Module size: 16344 B before the change, under the 24576 B `tools/` gate.

## Compatibility considerations

- `tests/tools/test_check_db_separation.py` is the gate's own test and must pass unchanged with the
  widened inventory; it is the row's Related Test in the Plan.
- The same inventory is consumed by the deploy pre-deploy check and the CI `lint` job, so this row
  must ship in the same commit as document 01.

## Security considerations

- N/A: the tool is a safety gate; widening the inventory does not weaken any check, it extends the
  check's coverage to the new tables.

## Rollback considerations

- Revert this commit together with document 01: reverting only the inventory makes the gate fail on
  the schema, and reverting only the schema leaves unused inventory entries that the gate reports as
  stale.

## Validation plan

- `uv run python tools/check_db_separation.py`
- `uv run pytest tests/tools/test_check_db_separation.py -q`
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`

## Completion criteria

- AC-1 and AC-8: the gate reports every `eventbus.sqlite` table, including the two new ones, as owned
  by the EventBus store, reports no cross-store placement or path finding, and exits 0.

## Out of Scope

- The DDL itself (document 01) and the six-store documentation inventory (document 35).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two table names to the eventbus inventory entry | Completed | 20261129-112517 | 20261129-112517 | Implemented and validated 2026-11-29: gate reports no violations, own tests 14 passed unchanged, module-size gate OK. |
| 2 | Run the validation commands in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112517 | 20261129-112517 | Implemented and validated 2026-11-29: gate reports no violations, own tests 14 passed unchanged, module-size gate OK. |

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
- **Requirement ID**: `REQ-001` (persist the approved registry and maintenance-state tables)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `tools/check_db_separation.py`
