# Build the agent session test databases from the production schema module

## Priority
Medium

## Summary
Seven agent test modules hand-copy the `sessions` / `messages` DDL into a private `_SCHEMA_SQL` literal, and 26 test modules define their own `_FakeSQLiteHelper`. The copies have already drifted from `scripts/db/schema_sql.py`, and two service tests import the private fixtures out of a sibling test module. Extract one shared test fixture built from the production schema module, following the precedent already used by the memory tests.

## Background
- `_SCHEMA_SQL` literals exist in 14 test modules overall. In the agent domain, seven define a `sessions` + `messages` DDL copy: `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_regression_undo_artifact.py`. Three of them are byte-identical apart from column-alignment whitespace; two more differ the same way.
- The copies are already out of sync with production. The production session template in `scripts/db/schema_sql.py` (`_SESSION_SCHEMA_TEMPLATE`) declares `created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))`; the test copies use `DEFAULT (datetime('now'))`, which produces a different timestamp format (`YYYY-MM-DD HH:MM:SS` versus `YYYY-MM-DDTHH:MM:SSZ`).
- The precedent for not copying exists inside the same test tree: `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py` and `tests/agent/test_repl_health.py` build their fixtures from `db.schema_sql` (`build_session_schema_sql(...)`, `build_workflow_schema_sql()`), and `test_memory_retriever.py` documents that it reads the session DDL from `db.schema_sql` with a documented stand-in per `vec0` table.
- `class _FakeSQLiteHelper` is defined in 26 test modules, and `tests/agent/services/test_session_transition.py` and `tests/agent/services/test_session_title.py` import `_SCHEMA_SQL, _FakeSQLiteHelper` from `tests.agent.test_session_restore` rather than from a shared module.
- `tests/agent/_config_test_defaults.py` and `tests/agent/_producer_registry.py` show the established shape of a shared agent-domain test fixture module: an underscore-prefixed module under `tests/agent/`.
(Explicit in code, Confidence: High. The drift is Verified by comparing the literals with `_SESSION_SCHEMA_TEMPLATE`.)

## Problem
Three costs, in increasing order of seriousness:
- Schema drift is invisible. A migration to `scripts/db/schema_sql.py` does not touch the seven copies, so the session tests keep asserting against a schema the product no longer creates. The `created_at` default already differs, which means any test that reads `created_at` back is reading a format production never writes — including `/session list`'s `created_at` handling that `issues/20261214-111828_sessrev004_type-list-sessions-rows.md` is about to type.
- Cross-module private imports couple unrelated tests. `tests/agent/services/test_session_transition.py` depends on `tests/agent/test_session_restore.py` staying importable and keeping those private names; renaming or splitting the restore test breaks a service test for a reason unrelated to the behavior it covers.
- The fake-helper variant differences are hard to see. Twenty-six near-identical helpers mean a fix to the fake (for example making `begin_immediate` or `executemany` behave like the real helper) has to be found and applied in every copy, and a test can pass against a fake that does not model the real store.

## Reason for Change
The session-domain work in this batch changes persistence boundaries (`sessrev003` moves the `sessions` statements, `sessrev004` types the row shape). Those changes are exactly the kind that a stale test schema hides, so consolidating the fixture first makes the later test updates assert against the real DDL.

## Implementation Intent
One agent-domain test fixture module owns "an in-memory session database with the production schema" and "a fake `SQLiteHelper` that stands in for the real one". The schema comes from `db.schema_sql` rather than a copy, with an explicit, documented stand-in only where the real DDL needs an unavailable extension (the `vec0` pattern in `test_memory_retriever.py`). Test modules import the fixture instead of defining their own. Private-name imports between test modules are removed.

## Target Files or Areas
- `tests/agent/_config_test_defaults.py` (precedent only, not a target)
- new shared fixture module under `tests/agent/`
- `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_session_title.py`
- `scripts/db/schema_sql.py` (read-only: the schema source of truth)

## Required Changes
- Add a shared agent-domain fixture module providing the session-schema SQL built from `build_session_schema_sql(...)` and one fake `SQLiteHelper`.
- Replace the seven agent-domain `_SCHEMA_SQL` literals with the shared fixture, keeping the `vec0` stand-in behavior where a test needs it.
- Replace the per-module `_FakeSQLiteHelper` definitions in the session-path test modules with the shared fake.
- Remove the `from tests.agent.test_session_restore import _SCHEMA_SQL, _FakeSQLiteHelper` imports from the two service tests.
- Add a guard test that the fixture's schema matches `db.schema_sql` so the drift cannot silently return.
- Keep the rag-domain and db-domain copies out of this change (see Out of Scope).

## Constraints
- Do not change the fake helper's semantics in the consolidating change; unify the copies first, then fix any modeling gap in a separate change so behavior changes are attributable.
- Tests that patch `agent.session.SQLiteHelper` by module path depend on the facade keeping that import name (`patch("agent.session.SQLiteHelper")` is the established convention). The shared fake must be patchable the same way.
- Tests that rely on `DEFAULT (datetime('now'))` formatting may depend on the current fake format; switching to the production default must be checked per test, and any test that asserted the fake-only format must be updated in the same change and reported.
- Keep tests deterministic: the production default is a wall-clock value, so tests that compare timestamps must keep injecting explicit values.
- The rag-domain `_SCHEMA_SQL` copies describe `rag.sqlite` and are a different domain's decision.

## Acceptance Criteria
- No agent-domain test module defines a `sessions` or `messages` DDL literal; `rg "_SCHEMA_SQL" tests/agent` shows only imports from the shared fixture.
- No test module imports a private name from another test module.
- The shared fixture's DDL is produced by `db.schema_sql`, and a test asserts it matches.
- The session test suite passes with the same number of tests and the same assertions as before, except where a fake-only timestamp format was being relied on.

## Testing Expectations
- Baseline before the change: record the session-domain test count and results (`tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/services/`).
- After the change, the same selection must be green with identical counts.
- New guard test asserting the shared fixture equals the production session schema.
- `uv run pytest tests/agent`, then the full suite; `uv run ruff check tests` for the new module and removed duplication.

## Documentation Impact
Update required: record the rule in `rules/coding.md` Mandatory conventions that agent-domain tests build session databases from `db.schema_sql` and must not copy DDL. If the shared fixture module needs a description, follow the style of `tests/agent/_config_test_defaults.py`'s module docstring. No new docs page.

## Out of Scope
- `rag` and `db` domain `_SCHEMA_SQL` copies and `_FakeSQLiteHelper` definitions.
- Fixing semantic gaps in the fake helper (a follow-up once the copies are unified).
- Production schema changes in `scripts/db/schema_sql.py`.
- `tests/conftest.py`'s production-path isolation machinery.

## Dependencies
- `issues/20261214-111827_sessrev003_extract-sessions-table-sql.md` and `issues/20261214-111828_sessrev004_type-list-sessions-rows.md` both rewrite session tests; landing this fixture first means each of them updates one fixture instead of several copies.
- `issues/20261214-102129_replrev011_dedup-command-test-harnesses.md` (open) consolidates the command-test stub harnesses; align the shared fixture's location and naming with it rather than creating a second helper module.

## Unresolved Questions
- Needs confirmation: whether any agent test deliberately asserts the `datetime('now')` timestamp shape. Inspect the assertions that read `created_at` before switching the default.
- Needs confirmation: whether `build_session_schema_sql(dims, vector_enabled=...)` is the right entry point for tests that do not use vectors, or whether a lighter session-only DDL helper should be exposed in `db.schema_sql`. Confirm with the owner of `scripts/db/schema_sql.py`.
- `不明`: how many of the 26 `_FakeSQLiteHelper` definitions are identical enough to share one fake, and how many carry test-specific behavior. Enumerate them before consolidating, and consolidate only the identical ones.

## AI Implementation Instruction
Consolidate first, change semantics never: the consolidating commit must not alter what any test asserts. Enumerate the existing fake-helper definitions and group them; consolidate only the group that is behaviorally identical and report the rest. Build the schema from `db.schema_sql`, never a new copy. Where the production default changes a test's observable timestamps, update the test to inject an explicit value rather than weakening the assertion.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The drift, the counts, and the precedents hold, but three scope corrections are needed (uncounted DDL copies, a third private-import site, and a dependency status) and the two Needs-confirmation items resolve cleanly.

- Drift confirmed: `scripts/db/schema_sql.py:84-159` (`_SESSION_SCHEMA_TEMPLATE`) declares `created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` for both `sessions` (`:87`) and `messages` (`:98`); all 14 `created_at` defaults across the seven agent copies use `DEFAULT (datetime('now'))` (two per module). The seven `_SCHEMA_SQL` definers are exactly as listed (`test_agent_session.py:41`, `test_turn_persistence.py:45`, `test_undo_db_memory_parity.py:30`, `test_history_compression_consistency.py:42`, `test_session_restore.py:609`, `test_session_message_repo.py:28`, `test_regression_undo_artifact.py:32`), each copy holding only `sessions` + `messages` (`rg -c "CREATE TABLE"` = 2). Total `^_SCHEMA_SQL = ` literals: 14 tree-wide, matching Background.
- Correction (uncounted sessions DDL copies): `rg -l "CREATE TABLE IF NOT EXISTS sessions" tests/agent` finds **ten** modules. Beyond the seven: `tests/agent/test_llm_turn_runner.py:855` (`_ROUND_SCHEMA_SQL` — its `messages.session_id` lacks `REFERENCES ... ON DELETE CASCADE`, a second drift class), `tests/agent/test_tool_round_completion.py:259` (`_ROUND_SCHEMA_SQL`), `tests/agent/test_regression_diagnostic_persist.py:161,`:190 (inline `_SESSIONS_SCHEMA`, two copies in one file). AC-51 ("no agent-domain test module defines a `sessions` or `messages` DDL literal") requires adding these three modules to scope; the memory `_CANONICAL_SCHEMA_SQL`/`_EVENT_SCHEMA_SQL` (episodic_events only) and `services/test_rag_index_integrity.py:29` (documents/chunks) are out of scope as written.
- Correction (private imports): three importer modules, not two — `services/test_session_title.py:19` and `services/test_session_transition.py:28` import `_SCHEMA_SQL, _FakeSQLiteHelper` from `tests.agent.test_session_restore`, and `tests/agent/test_orchestrator.py:47-51` imports `_SCHEMA_SQL`, `_FakeSQLiteHelper`, **and `_write_lock`** from `tests.agent.test_turn_persistence` (used at `:3886`, `:3973`, `:3991`). AC-52 must be scoped to the session-fixture family (`_SCHEMA_SQL`, `_FakeSQLiteHelper`, `_write_lock`) in these three importers; other pre-existing cross-test imports (`test_tool_policy`'s `_runtime_tool` trio, `test_orchestrator`'s `_make_ctx` consumed by `workflow/test_adapter_guards.py:29`, etc.) are separate debt the plan must not silently absorb.
- Precedents confirmed, plus a fourth the issue misses: `memory/test_memory_retriever.py:34,`:227 (`_plain_ddl(build_session_schema_sql(_EMBED_DIM))`, vec0 stand-in documented in the module docstring `:6`), `memory/test_memory_vec_session.py:23,`:79, `test_repl_health.py:29` (`build_workflow_schema_sql()`), and `test_session_memory_boundary.py:23,`:170 — which duplicates `_plain_ddl` (`:60`, also duplicated at `test_memory_retriever.py:76`); the shared fixture should own one `_plain_ddl`-style stand-in and both modules can later reuse it.
- Unresolved Question 2 resolved: `build_session_schema_sql(dims, *, vector_enabled=True)` (`schema_sql.py:178-187`) **is** the right entry point — with `vector_enabled=False` it returns the template without `vec0` (the only `vec0` table, `episodic_events_vec`, lives in `_SESSION_VECTOR_DDL` at `:164-170`), adding `session_diagnostics`, `episodic_events`, `episodic_relations`, and the fts5 table beyond the two the old copies had (harmless `IF NOT EXISTS` additions; fts5 works in this environment because the memory precedents execute it un-substituted). No lighter session-only helper is needed: `dims` is still a required positional (template `DIMS` placeholder), so the fixture should define one documented dims constant following the `_EMBED_DIM` pattern, and vector-needing tests pass `vector_enabled=True` with the `_plain_ddl` stand-in.
- Unresolved Question 1 resolved: **no agent test asserts the `datetime('now')` format shape**. Every `created_at` consumption is format-agnostic: `test_turn_persistence.py:395-418` compares round-tripped values; `test_session_message_repo.py:851-949` reads `created_at` by column index and injects an explicit `'2000-01-01T00:00:00Z'` (`:949`). Switching to the production default is safe; the determinism constraint is satisfied as-is because existing tests inject values rather than relying on the default.
- `不明` resolved by enumeration: the 26 `_FakeSQLiteHelper` definitions collapse to **21 behaviorally distinct shapes** (docstring/comment-normalized); within the 17 agent-domain definers only one pair is identical (`test_regression_undo_artifact.py` + `test_undo_db_memory_parity.py`). Method-set deltas: `reset` + `write_transaction` only in `test_agent_session.py`, `test_regression_undo_artifact.py`, `test_undo_db_memory_parity.py`; `_guard` only in `test_session_message_repo.py` and `test_turn_persistence.py`; `interrupt_when` only in `test_session_memory_boundary.py` (the real helper has it, `scripts/db/helper.py:188`); `executemany` missing from the memory/diagnostic/dedup fakes; `begin_immediate` missing from `test_llm_turn_runner.py` and `test_session_restore.py`. Practical consolidation: define the shared fake with the session-path core contract (`open`, `execute`, `executemany`, `fetchall`, `commit`, `begin_immediate`, `close`, `__enter__`/`__exit__`) and let modules with extras subclass it in place; do not add missing methods to a module's fake under the no-semantics-change constraint unless the shared core already had them.
- Dependency status corrected: `replrev011` is **not open** — its issue is archived (`issues/done/20261214-102129_...md`), its plan is Frozen in `plans/done/20261215-115535_...md` with Execution Status "In Progress", and no procedure exists in `implementations/` or `implementations/done/`: `tests/agent/commands/_mcp_stubs.py` was never created. The naming alignment it requests is still achievable — follow the same pattern (underscore-prefixed shared module in its domain directory, e.g. `tests/agent/_session_test_store.py`) — with no collision to resolve. The landing-before order vs `sessrev003`/`sessrev004` is confirmed as intended: 013 rewrites `tests/agent/test_agent_session.py` and `tests/agent/test_session_message_repo.py`, both shared rows with those two issues, so 013 must land before their test updates.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-112931
- **Related target files**: `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_session_title.py`, `scripts/db/schema_sql.py`
