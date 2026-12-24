# rules/persisted-schema-change.md — Checklist for persisted SQLite schema changes

Planning-time checklist for any change to a persisted SQLite schema: DDL or anything that changes the
shape of a persisted database. It is guidance, not a gate: a Plan records the outcome of each item (applies,
does not apply and why, or open question) in its Design or Risks. Each item states the rule, why
it matters in this repository, and a verification (a command, a test, or the scratch-database
recipe below). Framework files are cited by path only; read them for current facts.

Framework files: `scripts/shared/schema_fingerprint.py` (shape fingerprint; `assert_matches` is
the only mechanism that accepts or refuses a persisted database), `scripts/db/schema_sql.py` and
`scripts/eventbus/schema.sql` (canonical DDL), `scripts/eventbus/db_conn.py::_init_schema` and
`scripts/eventbus/db_conn.py::open_db` (startup apply path), and `scripts/eventbus/db_tools.py`
(`ensure` CLI). Historical note: the migration runner and registry (`scripts/shared/db_migrations.py`,
`scripts/db/migrations_workflow.py`, `scripts/eventbus/migrations.py`, `scripts/eventbus/migrate.py`)
and the marker tables (`schema_migrations`, `workflow_schema_version`) were removed by plans
compatrm004 and adrrev005. A shape deviation is refused and the operator archives and recreates the
database.

## Scratch-database recipe

Used by items 3, 4, 5 and 7. Never run it against a database under `/opt/llm/`.

1. Create a scratch database in a temporary directory with the previous canonical shape (apply the
   DDL as it was before the change), and seed rows that exercise the change: parent and child rows,
   rows with every status value, rows with NULL in nullable columns.
2. Apply the changed DDL to the scratch database the way the change expects the operator to get the
   new shape, with foreign keys enforced as for write connections (`scripts/db/helper.py`).
3. Compare row counts per table before and after, run `PRAGMA foreign_key_check` and
   `PRAGMA integrity_check`, and compare the resulting shape with a freshly created canonical
   database (fingerprint or schema dump).
4. Record the outcome in the Plan.

## 1. Each database has its own canonical DDL

- Rule: name every database whose canonical DDL the change touches (`scripts/db/schema_sql.py`,
  `scripts/eventbus/schema.sql`).
- Why: a shape is checked per database, so changing one store and not another leaves them in
  disagreement.
- Verification: `rg -n "<table>" scripts/` lists every DDL, writer, and reader; the Plan names each
  one it changes.

## 2. A shape change moves the fingerprint

- Rule: any table, column, index, constraint, foreign key, or trigger change alters the schema
  fingerprint (`scripts/shared/schema_fingerprint.py`). The Plan states that existing databases are
  refused and how the operator archives and recreates them.
- Why: the startup shape gate compares a database with canonical DDL, so existing databases fail it
  after the change.
- Verification: recipe step 3 (fingerprint comparison); `uv run python tools/check_db_separation.py`
  for table ownership and cross-database references.

## 3. Table rebuild and foreign-key cascade

- Rule: when data is carried over, SQLite cannot alter a column's constraints in place, so a rebuild
  is create, copy, drop, rename. `DROP TABLE` on a parent with foreign keys enforced runs an implicit
  delete and cascades to child rows. `PRAGMA foreign_keys=OFF` is a no-op inside a transaction.
- Why: a rebuild of a parent table can silently delete child rows while every check on the parent
  passes.
- Verification: recipe step 3 with child rows seeded for each rebuilt parent; row counts of child
  tables must be unchanged and `PRAGMA foreign_key_check` empty.

## 4. NOT NULL without a default, and schema versus write path

- Rule: a new `NOT NULL` column needs a default or a backfill, and the write path must populate
  it. Schema and the code that writes the column ship in one release unit, in an order where no
  intermediate state exists in which an existing `INSERT` fails.
- Why: a `NOT NULL` column without a default makes every existing `INSERT` that omits it raise,
  including inserts in tests and in other modules.
- Verification: `rg -n "INSERT (OR \w+ )?INTO <table>" scripts/ tests/` lists every writer; each
  is updated or shown to be unaffected. Recipe step 1 seeds rows whose columns predate the change.
  Tightened constraints (`CHECK`, `NOT NULL`) need a seed with every value currently stored.

## 5. Canonical DDL is the only source of the shape

- Rule: change canonical DDL; do not add a second place that creates or alters the shape.
- Why: two sources make a fresh database and an altered one differ, and the gate refuses it.
- Verification: the schema tests (`tests/db/test_create_schema.py`,
  `tests/db/test_schema_validation_per_database.py`, `tests/eventbus/test_eventbus_schema_version.py`)
  pass.

## 6. Tests that pin the shape

- Rule: before changing DDL, find tests that assert the table, column, or index set, and update them
  in the same change.
- Why: such a test fails late and looks unrelated.
- Verification: `rg -n "<table>|<column>" tests/` lists the pinning tests; the Plan names the ones it
  updates.

## 7. Rows with an old meaning

- Rule: when a change gives existing values a new meaning, or rejects values that retained rows
  may hold (new statuses, new constraints), decide explicitly what happens to those rows: fail
  closed with the offending rows listed, map automatically, or delete. The owner confirms the
  decision before the Plan is frozen.
- Why: production data was not inspected at planning time, so the change may meet rows the
  design never considered.
- Verification: recipe step 1 includes such rows. The Plan names the owner decision or records it as
  an unknown.

## Decision: documented recipe, no probe tool

A scratch-database probe tool is not built now. Reasons: the framework already runs a fingerprint
gate; a probe needs a seed shaped per change, so reuse across Plans is
unproven; `AGENTS.md` Global Rule 7 asks for a tool after three repetitions of the same operation.
Revisit when three Plans have used the recipe, or when a Plan author reports the recipe is too
costly to repeat.

## Origin

Findings in `plans/done/20261030-114041_wfrecovery001_workflow-recovery-state-machine.md`
(read-only retroactive review) mapped to the items above.

| Historical finding in that Plan | Item |
|---|---|
| Rebuild of `tasks`, `attempts`, `processed_events` to add `CHECK` and `NOT NULL` (Design, Migration) | 3, 4 |
| `attempt_number NOT NULL` backfilled with `ROW_NUMBER()` and a unique index | 4 |
| Existing tests seeding raw status rows must use the new status vocabulary (UNK-06) | 4, 7 |
| Retained rows violating the new constraints; precondition fails closed (UNK-07, Risks) | 7 |
| The shape change shipped with a backup-gate rollback | 5 |
| Version numbers assigned in landing order across Plans; two Plans must not target one version | 1 (partly) |
| Schema row must land before the code rows that use it (Assumptions, execution order) | 4 |
| Pinned version facts changed between drafting and implementation | 6 (partly) |
| Concurrent writers, `BEGIN IMMEDIATE`, unique-index backstop | Not covered: write concurrency, not a schema-change pitfall |
| Stale `path:line` citations re-verified | Not covered: general Plan verification, not schema-specific |
| Foreign-key cascade on rebuild, version-store split, fingerprint stamp | Not raised in that Plan; items 1, 2, 3 would have raised them at planning time |
