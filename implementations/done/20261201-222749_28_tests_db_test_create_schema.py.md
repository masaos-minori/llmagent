# Assert the Canonical Session Shape in the Schema Tests

## Goal

Make the session-schema test fixtures and their table assertions cover the canonical event, relation, required FTS,
and optional Vector tables (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/db/test_create_schema.py` changes.
- The DDL source is `scripts/db/schema_sql.py`; the drift-matrix test is its own implementation row.

## Assumptions

- The canonical table names follow `UNK-05` through the DDL row; the test asserts the names the DDL declares rather
  than naming a table of its own.
- `tests/` is not a scan root of `tests/tools/test_legacy_memory_surface_inventory.py`, so this row does not change any
  fence enumeration, and the legacy assertions stay because the legacy DDL items remain declared.
- `memories_vec` requires the sqlite-vec extension, so the fixture keeps the existing fallback DDL when the extension
  is unavailable.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- The fixture DDL is extended with the canonical tables instead of replacing the legacy fixture tables, so the
  existing table-presence assertions continue to describe the additive shape.
- The assertion for the `semantic` CHECK alternative stays, because the DDL keeps that alternative until the amem008
  cutover.

## Alternatives considered

- Rewrite the fixtures on the canonical shape only: rejected, the schema builder still declares the legacy items, so a
  fixture without them would no longer match the DDL this test compares against.

## Implementation
### Target file
`tests/db/test_create_schema.py`

### Procedure

- Extend the session fixture DDL with the canonical event, relation, FTS, and Vector entries and add the table-presence
  assertions for them.
- Keep the existing assertions for `memories`, `memories_fts`, `memories_vec`, `memory_links`, the `semantic` CHECK
  alternative, `pinned`, and the no-`rag`-tables checks.

### Method

- Fixture and assertion additions only; the fixture factory signature and the idempotency test stay unchanged.

### Details

- The canonical assertion is name-based, so it resolves against whatever names the DDL row declares.
- The drift behavior asserted here is that a persisted database matching only the legacy shape is refused, not migrated.

### Companion test files
- N/A: this row is its own implementation row; the fence inventory test is not a companion of this row.

## Compatibility considerations

- `tests/db/test_schema_validation_per_database.py` pins the drift matrix separately, so the two rows must agree on the
  canonical names.

## Security considerations

- N/A: test fixtures only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/db/test_create_schema.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The schema test fixtures and assertions cover the canonical session shape while the legacy assertions remain passing.

## Out of Scope

- The canonical DDL (`scripts/db/schema_sql.py`), the drift matrix (`tests/db/test_schema_validation_per_database.py`),
  and the table names (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the session fixture DDL with the canonical tables | Completed | 20261202-162830 | 20261202-162830 | Deviation: the fixture is split into a legacy block and a canonical block, because the drift case in the Details needs the legacy-only shape to be constructible; _SESSION_SCHEMA_NO_VEC0 is the concatenation, so the fixture factory and the idempotency test are unchanged. The canonical vec0 entry stays excluded (extension), and the fixture carries the canonical type index so the shape the gate compares against mirrors the DDL. Canonical names follow the decision recorded in the DDL row. |
| 2 | Add the canonical table-presence assertions | Completed | 20261202-162830 | 20261202-162830 | 3 cases added: canonical table presence, the name agreement between the fixture and the canonical builder (the names are read from the DDL text, so a rename is visible here), and the Details claim that a persisted legacy-only session database is refused rather than migrated. Existing legacy assertions unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-162830 | 20261202-162830 | tests/db/test_create_schema.py: 74 passed (3 added). Impact-selected run: 74 passed; tests/db/test_schema_validation_per_database.py agrees on the canonical names. Gates pass. No docs change: docs/00_index.md has no task-scope row for the schema-test fixture scope. |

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
- **Requirement ID**: `REQ-013` (test coverage of the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/db/test_create_schema.py`
