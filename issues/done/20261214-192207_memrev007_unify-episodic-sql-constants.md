# The episodic SQL constant module supplies two of five statements while the write path re-types the other two as literals

## Priority
Medium

## Summary
`scripts/agent/memory/sql_constants.py` declares five canonical statements, but the only production importer (`write_ops.py:20`) takes two of them. The statements the write path actually executes for the FTS and Vector rows exist as inline string literals (`write_ops.py:122`, `:128`) that duplicate two constants in the module those literals bypass, one constant is used by nobody, and the one test that checks "the statement constants name tables the DDL declares" reads the module - so it validates statements production does not execute while the executed ones go unchecked. Collapse the set to one home.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

The module (`scripts/agent/memory/sql_constants.py`, 2050 B, 45 lines) declares:

| Constant | Line | Production importer | Test importer |
|---|---|---|---|
| `_EPISODIC_INSERT_SQL` | `:5-11` | none | none |
| `_EPISODIC_UPSERT_SQL` | `:13-28` | `write_ops.py:20`, used `:117` | `tests/db/test_db_store_impl.py:25`, used `:611` |
| `_EPISODIC_FTS_INSERT_SQL` | `:31` | none | `tests/db/test_db_store_impl.py:24`, used `:612` |
| `_EPISODIC_VEC_INSERT_SQL` | `:35-37` | none | `tests/db/test_db_store_impl.py:26`, used `:613` |
| `_RELATION_INSERT_SQL` | `:42-45` | `write_ops.py:20`, used `:168`, `:174` | `tests/db/test_db_store_impl.py:27`, used `:614` |

Per-constant `rg` results (whole repository, excluding `__pycache__`) are exactly the rows above: each constant name appears only in its own definition, the two `write_ops.py` lines, and the test file.

What the write path executes instead (`scripts/agent/memory/write_ops.py:110-140` `_insert_event`):
- `:117` `db.execute(_EPISODIC_UPSERT_SQL, _build_event_params(event))` - uses the constant.
- `:120` `db.execute("DELETE FROM episodic_events_fts WHERE event_id = ?", ...)` - a literal; no constant exists for it in `sql_constants.py`.
- `:121-124` `db.execute("INSERT INTO episodic_events_fts (event_id, content, summary, entities) VALUES (?,?,?,?)", ...)` - character-for-character the same SQL as `sql_constants.py:31`.
- `:127-130` `db.execute("INSERT OR REPLACE INTO episodic_events_vec (event_id, embedding) VALUES (?,?)", ...)` - the same SQL as `sql_constants.py:36`.
- `:143-148` `_event_postcondition` runs its own literal `SELECT COUNT(*) FROM episodic_events WHERE event_id = ?`.

So the FTS insert and the Vector insert exist twice: once as an unread constant and once as the literal that actually runs. `rg -n "INSERT INTO episodic|DELETE FROM episodic|INSERT OR REPLACE INTO episodic" scripts/agent/memory/*.py` shows both copies side by side.

The test that is supposed to catch drift reads the unused copy:
- `tests/db/test_db_store_impl.py:605-616` `test_canonical_statements_resolve_against_the_ddl_shape`, docstring: "The statement constants name tables the DDL declares, so a rename in either source is visible here." It builds `canonical_used` from `_EPISODIC_UPSERT_SQL`, `_EPISODIC_FTS_INSERT_SQL`, `_EPISODIC_VEC_INSERT_SQL`, `_RELATION_INSERT_SQL` (`:611-614`) and asserts `canonical_used <= declared`.
- Consequence: renaming `episodic_events_fts` inside `write_ops.py:122` (the executed literal) would not be caught by this test, because the assertion only inspects the constants. The guard covers a copy nothing executes.
- The same file's `TestCanonicalWritePath` (`:620-640`) does exercise the real write path (`save_event`), but only through the resulting rows, never through the SQL text, so the duplication itself is not asserted in either direction.

Unused statement: `_EPISODIC_INSERT_SQL` (`sql_constants.py:5-11`) is the plain `INSERT` twin of the upsert. No module or test imports it, and the canonical save path uses the upsert (`write_ops.py:117`), so a plain insert has no caller.

Module reach: `sql_constants.py` has no entry in `registry/manifests/`, no mention in any `docs/` page, and no line in `tools/check_docstrings_baseline.txt` (`rg -n "sql_constants" registry docs tools` returns nothing). Deleting the module therefore has no documentation or manifest consequence, unlike the memory module deletions `memrev009` and `memrev010` propose.

Size context for the 2 KB consolidation question: `sql_constants.py` is 2050 B (just above the 2 KB line) and `write_ops.py` is 7447 B, so consolidation here is justified by single-consumer structure rather than by the size threshold.

## Problem
- Two different strings encode the same statement, and the executed one is the unguarded one: an edit to the FTS or Vector SQL can be applied to the literal while the constant stays stale, and the drift test keeps passing.
- The drift guard gives a false sense of safety: its docstring claims renames are visible "in either source", but it reads only the constants, not the literals the code runs.
- A five-constant module with two consumers invites the next contributor to add a statement there that nothing reads, exactly as `_EPISODIC_INSERT_SQL` already is.
- The FTS DELETE at `write_ops.py:120` is the one statement of the canonical write sequence with no named constant at all, so the write path's statement set is not enumerable from one place.

## Reason for Change
- Correctness: the canonical write sequence (`episodic_events`, `episodic_events_fts`, `episodic_events_vec`) is the data-integrity core of the memory layer, and its SQL should have one auditable definition.
- Test value: the existing DDL-shape test can become a real guard if it reads the statements the write path executes.
- Maintainability: two homes for one statement guarantee that future edits land in one and silently leave the other behind.
- Production use (2026-12-15): the write sequence moves from test-only to production-executed, so an unguarded literal becomes an unguarded production statement.

## Implementation Intent
Option A (reviewer's lean) - move the constants into the consuming module and delete the file:
- Keep `write_ops.py` as the single definition site: define `_EPISODIC_UPSERT_SQL`, `_EPISODIC_FTS_INSERT_SQL`, `_EPISODIC_VEC_INSERT_SQL`, `_EPISODIC_FTS_DELETE_SQL` (new, covering `write_ops.py:120`), and `_RELATION_INSERT_SQL` as module-level constants there, and make `_insert_event` (`:117`, `:120`, `:121-124`, `:127-130`) reference all four by name.
- Delete `scripts/agent/memory/sql_constants.py` including `_EPISODIC_INSERT_SQL`, and update `tests/db/test_db_store_impl.py:23-27` to import from `agent.memory.write_ops`.

Option B - make the module authoritative:
- Keep `sql_constants.py`, add `_EPISODIC_FTS_DELETE_SQL`, and replace the literals at `write_ops.py:120`, `:122`, `:128` with imports; delete `_EPISODIC_INSERT_SQL` as the unused statement.

Either option:
- Point the DDL-shape test at the statements the write path actually executes (`write_ops.py` constants after the change), so the assertion guards live code.
- Keep the `_EPISODIC_UPSERT_SQL` text unchanged: its column list and `ON CONFLICT` update set are the shape `tests/db/test_db_store_impl.py` and the DDL compare against.

## Target Files or Areas
- `scripts/agent/memory/sql_constants.py` (whole file; 45 lines)
- `scripts/agent/memory/write_ops.py` (`:20` import, `:110-148` `_insert_event` and `_event_postcondition`, `:168`, `:174`)
- `tests/db/test_db_store_impl.py` (`:23-27` imports, `:605-616` DDL-shape test)

## Required Changes
- Land one home for the five (or four) statements: after the change, `rg -n "INSERT INTO episodic|INSERT OR REPLACE INTO episodic|DELETE FROM episodic" scripts/agent/memory` must list each statement once, not twice.
- Delete `_EPISODIC_INSERT_SQL` (no importer in production or tests) rather than carrying it forward, unless the owner states a planned use.
- Give the FTS DELETE a name so the whole canonical write sequence is a named set.
- Re-point the test import and keep `test_canonical_statements_resolve_against_the_ddl_shape` asserting the same `canonical_used <= declared` relation against the new home.

## Constraints
- The SQL text must stay byte-identical: this is a single-source refactor, not a query change. No column list, `ON CONFLICT` clause, or `INSERT OR REPLACE` semantics may change (`memc001`, `amem003` settled the canonical write shape).
- Do not move the statements into `scripts/db/`: they are memory-owned DDL usage, and `db/schema_sql.py` owns the schema, not the memory write statements. The reviewer explicitly rejected relocating `sql_constants.py` into `scripts/db/` during review - the import-layer contract (`skills/DESIGN.md` Shared Vocabulary) keeps the statements in the package that runs them.
- `write_ops.py` is also the site of `tests/db/test_db_store_impl.py`'s canonical write-path tests and is adjacent to `memrev004`'s blob-packing call site (`:129`); keep this refactor in its own commit so a constant move is separable from a byte-order change.
- `write_ops.py` is 7447 B and grows further under Option A; the module-size gate (`tools/check_module_size.py`, `DEFAULT_LIMIT = 32768`) has room, so the merge does not breach it - verify after the change rather than assuming.
- Private names (leading underscore) stay private: `tests/` importing them is already the repository's pattern (`tests/db/test_db_store_impl.py:23-27`), so no `__all__` change is required.

## Acceptance Criteria
- Each canonical statement string appears exactly once under `scripts/agent/memory/` (verified by the `rg` command in Required Changes).
- `rg -n "sql_constants" scripts tests docs registry tools` returns no match after Option A.
- `test_canonical_statements_resolve_against_the_ddl_shape` passes and now reads constants the write path executes; a deliberate table-name typo introduced in `write_ops.py` makes it fail (run once, then revert).
- `uv run pytest tests/db/test_db_store_impl.py tests/agent/memory -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` stay green.

## Testing Expectations
- Before the change, add a test that asserts `write_ops.py`'s executed FTS and Vector statements equal the `sql_constants.py` texts, so the duplication is captured as a passing assertion; after the merge, that test collapses into a single-source check (or is deleted with the duplicate it pinned).
- Keep `TestCanonicalWritePath` (`tests/db/test_db_store_impl.py:620-640`) green unchanged: it is the behavioral lock for the write sequence and must not be rewritten during a constant move.
- Mutation check: change one table name in the merged constant and confirm the DDL-shape test fails; revert.

## Documentation Impact
- None required: `sql_constants.py` is not named in any `docs/` page, manifest, or docstring baseline, and `write_ops.py`'s module docstring (`write_ops.py:2-6`) already describes the module's responsibility without naming a constants file. If the merge makes `write_ops.py`'s statement set explicit, one sentence may be added to `docs/23_agent/agent_11_03_memory-module-reference.md`'s write-path line stating where the canonical statements are defined.

## Out of Scope
- The canonical write shape, the postcondition check (`write_ops.py:143-148`), and the capacity-refusal behavior (`:30-45`): all settled by `amem003` and `memc001`.
- The blob byte order at `write_ops.py:129` (`memrev004`).
- The `episodic_events` schema itself and `scripts/db/schema_sql.py`.
- Merging the small memory modules `exceptions.py`, `fts_query.py`, `types.py`, `rrf.py`, and `enums.py` (`memrev009`).

## Dependencies
- `memrev009` (sub-2 KB module consolidation) should not also move `sql_constants.py`: this issue owns that file so the two do not race. Land this one before `memrev009`'s commit.
- `memrev004` touches `mapper.py` and is called from `write_ops.py:129`; sequence either order, but not in the same commit.
- No functional dependency on `memrev001`, `memrev002`, `memrev003`, `memrev006`: the constant set is the same either way. Ordering note: `memrev001` was decided as Option A (2026-12-15), so `write_ops.py` becomes a production write path; land this issue before that construction site so the DDL-shape guard covers the SQL production executes from its first run.

## Unresolved Questions
- Whether `_EPISODIC_INSERT_SQL` was kept as an intentional "insert-only" escape hatch for a future non-upsert write path: `不明`. No caller, test, or document uses it.
- Whether the FTS delete-then-insert pair (`write_ops.py:118-124`) is the permanent FTS5 sync strategy or a placeholder for a future `fts5 external-content` table: `不明`. The comment states only that "FTS5 has no upsert".
- Whether the repository wants SQL constants centralized in a per-package `sql_constants.py` pattern at all, given no other package has such a module (`rg -l "sql_constants" scripts` matches only this file): `不明`.

## AI Implementation Instruction
Prefer Option A. Read `write_ops.py` first and list every SQL string it executes (`:117`, `:120`, `:122`, `:128`, `:146`, `:168`, `:174`), then move the needed constants into `write_ops.py` verbatim, add `_EPISODIC_FTS_DELETE_SQL` for `:120`, replace the inline literals with those names, delete `sql_constants.py`, and update `tests/db/test_db_store_impl.py:23-27`. Do not reformat the SQL strings while moving them: a whitespace change makes the duplication check useless for this commit. Run the mutation check described in Acceptance Criteria before declaring the guard real.

## Traceability
- Finding: duplicated statement sources with a drift guard pointed at the unread copy.
- Evidence: `scripts/agent/memory/sql_constants.py:5,13,31,35,42`; `scripts/agent/memory/write_ops.py:20,117,120,121-124,127-130,146,168,174`; `tests/db/test_db_store_impl.py:23-27,605-616,620-640`.
- Related done work: `amem003` (canonical statements, REQ-007), `memc001` (vector-optional write path).
- Related open issues: `memrev004`, `memrev009`.
