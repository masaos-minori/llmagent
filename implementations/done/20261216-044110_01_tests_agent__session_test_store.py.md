## Goal

- Create the shared agent-domain fixture module `tests/agent/_session_test_store.py`: `session_ddl()` built from `db.schema_sql.build_session_schema_sql`, the module-level `write_lock` (new), and the three fake-helper classes (core, resettable, fault-injecting) whose per-method bodies are copied unchanged from the module definitions they replace (REQ-001, REQ-002). Nothing else is touched in this document's commit: it is the additive commit AC-6 describes.

## Scope

**Release unit**: shared fixture module with the drift guard

## Assumptions

- Verified at HEAD 146f02001: `scripts/db/schema_sql.py` holds `_SESSION_SCHEMA_TEMPLATE` at `:84-159` (sessions, messages, session_diagnostics, episodic tables; every `created_at` default `strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`), `_SESSION_VECTOR_DDL` at `:164-170` (the only `vec0` table), and `build_session_schema_sql(dims, *, vector_enabled=True)` at `:178-187`; the `DIMS` placeholder appears only in the vector block (`:168`) and the substitution (`:188`), so the fixture dims constant is inert in `vector_enabled=False` mode (Plan Assumptions).
- Fake body sources at HEAD: the core-shape body is `tests/agent/test_history_compression_consistency.py:61-103` (`open`, `execute`, `executemany`, `fetchall`, `commit`, `close`, `begin_immediate`, `__enter__`/`__exit__`); the auto-init block is `tests/agent/test_agent_session.py:79-83` (double-checked `id(conn)` membership under the module lock) with `reset()` at `:87-88`; `write_transaction` is defined at `tests/agent/test_agent_session.py:97`; the `_guard` hook with the message `injected turn-persistence failure` is `tests/agent/test_turn_persistence.py:80-83` with the `_state: dict[str, int] | None = None` init at `:77` and `_initialized_conns` at `:74`.
- `SESSION_FIXTURE_DIMS` (new): recommended value `4`, matching the documented precedent `_EMBED_DIM = 4` at `tests/agent/test_session_memory_boundary.py:29`; the guard test's equality assertion pins whatever value is chosen (Plan Assumptions) - an owner deviation from the recommendation is accepted without further changes.
- Shared-module shape precedent: `tests/agent/_config_test_defaults.py` (module docstring opens with its own path line) and `tests/agent/_producer_registry.py`, both underscore-prefixed modules under `tests/agent/` that test modules already import by dotted name.
- `session_diagnostics` is inside `_SESSION_SCHEMA_TEMPLATE`, so the replaced diagnostic-domain literal at `tests/agent/test_regression_diagnostic_persist.py:22-43` stays covered by the fixture DDL.
- Re-measured at the execution tree (HEAD 68dab0f1d): every cited range matched byte-for-byte - no anchor drift. Two body-shape findings the plan enumeration did not record. Finding 1: all three resettable modules' `commit` wraps `self._conn.commit()` in `with _write_lock:` (`tests/agent/test_agent_session.py:105`, `tests/agent/test_undo_db_memory_parity.py:91`, `tests/agent/test_regression_undo_artifact.py:94`) while the core-shape source `commit` is unguarded (`tests/agent/test_history_compression_consistency.py:80`); the resettable class therefore overrides `commit` with the locked body so the three suites stay byte-identical (REQ-004), and `tests/agent/test_agent_session.py:644-710` patches this fake across four `ThreadPoolExecutor` threads, making the lock the behavior-locked choice. Finding 2: `tests/agent/test_tool_round_completion.py:291` `begin_immediate` lacks the `sqlite3.OperationalError` swallow around ROLLBACK; the shared core carries the swallow variant at its core source `tests/agent/test_history_compression_consistency.py:87`; the difference surfaces only if ROLLBACK itself raises, gated by the core-group baseline run. Out-of-scope fake count: `rg -c "class _FakeSQLiteHelper" tests/agent` is 17, and after the ten consolidate, seven modules keep local fakes (`test_diagnostic_store.py`, `test_dedup_audit_correlation.py`, `services/test_rag_index_integrity.py`, `test_session_memory_boundary.py`, plus the three `tests/agent/memory/` modules) - the Plan Validation-plan row's expected "drops from 17 to 3" predates the three fakes landed by other batches; the correct expected count is 17 to 7 (AC-3's ten-module rule is unchanged).

## Design decisions

- Three named classes, not one union fake: `FakeSQLiteHelper` (new) (core) plus `ResettableFakeSQLiteHelper(FakeSQLiteHelper)` adding `write_transaction` and the locked-`commit` override recorded in Assumptions finding 1, and `FaultInjectingFakeSQLiteHelper(FakeSQLiteHelper)` overriding `execute`, `executemany`, and `begin_immediate` with the `tests/agent/test_turn_persistence.py` bodies that call the `_state` / `fail_next` `_guard` hook at its original call sites (Plan Design decision 3, REQ-002).
- The core class carries the auto-init block and `reset()` per REQ-002: the `id(conn)`-keyed `_initialized_conns` set plus `write_lock` (new) is the pattern `tests/agent/test_agent_session.py:79-83` and `tests/agent/test_turn_persistence.py:93-97` already share, so consolidating the classes collapses it once.
- The shared `_guard` uses the `injected turn-persistence failure` message copied from `tests/agent/test_turn_persistence.py:83`; `tests/agent/test_session_message_repo.py:60` today raises `injected session-repo failure` - message wording only, never asserted (the nearest assertion is the `assert "DatabaseError" in text` style log check at `tests/agent/test_turn_persistence.py:844`), so one shared message is behavior-neutral.
- `session_ddl()` runs `build_session_schema_sql(SESSION_FIXTURE_DIMS, vector_enabled=False)` on every call so the module imports no DDL text and a production schema change is picked up immediately (Plan Goal).

## Alternatives considered

- A `tests/conftest.py` fixture or a pytest-fixture-only design: rejected in Plan Design decision 1 - conftest is out-of-scope production-path machinery and the tests use the imported fake class, not fixtures.
- One union fake with every method: rejected in Plan Design decision 3 - it hides the variant differences the Issue calls a cost.
- Keeping the two fault-injection guard messages distinct by subclassing per module: rejected - no test asserts the message text, and a per-module subclass recreates the duplication the Plan removes.

## Implementation

### Target file
`tests/agent/_session_test_store.py` (new)

### Procedure

1. Re-measure the source ranges named in Assumptions against the then-current tree before copying (Plan Phase 1 re-capture rule).
2. Write the module docstring in the `_config_test_defaults.py` style (its own path as the first line, then a purpose paragraph recording that the fake method bodies are copied unchanged from the replaced definitions per REQ-002, and that the module is the single owner of the agent-session test schema).
3. Define `SESSION_FIXTURE_DIMS` (new) (recommended `4`, one-line comment stating it is inert while `vector_enabled=False`), `session_ddl() -> str` returning `build_session_schema_sql(SESSION_FIXTURE_DIMS, vector_enabled=False)` (import `from db.schema_sql import build_session_schema_sql`), and `write_lock = threading.Lock()`.
4. Define `FakeSQLiteHelper` (new): `__init__(self, conn: sqlite3.Connection)`, the `_initialized_conns: set[int] = set()` class attribute, `open(self, *, write_mode: bool = False, row_factory: bool = False)` setting `sqlite3.Row`, `execute` with the auto-init block (double-checked `id(conn)` membership under `write_lock` (new), running `self._conn.executescript(session_ddl())`), then `executemany`, `fetchall`, `commit`, no-op `close`, the `begin_immediate` contextmanager (`BEGIN IMMEDIATE` / `COMMIT`, `ROLLBACK` on exception with the `sqlite3.OperationalError` swallow), `__enter__`/`__exit__`, and the `reset()` classmethod clearing `_initialized_conns` - bodies copied verbatim from the Assumptions sources (REQ-002).
5. Define `ResettableFakeSQLiteHelper(FakeSQLiteHelper)` adding only the `write_transaction` contextmanager copied from `tests/agent/test_agent_session.py:97`.
6. Define `FaultInjectingFakeSQLiteHelper(FakeSQLiteHelper)`: `__init__` also sets `self._state: dict[str, int] | None = None`; add `_guard` copied from `tests/agent/test_turn_persistence.py:80-83`; call `self._guard()` at the same call sites the source fake uses (`execute`, `executemany`, `begin_immediate`).
7. Land this module in its own commit together with the guard test described in the `test_agent_session.py` document; the commit adds files and changes no other pre-existing test file (Plan Phase 2, AC-6).

### Method

- New module only; three class definitions and two constants plus one function, all bodies copied from the enumerated sources, zero edits to existing files in this document's commit.

### Details

- Signatures verified at HEAD: `open(self, *, write_mode: bool = False, row_factory: bool = False)` (`tests/agent/test_agent_session.py:71-75`); the minimal fake's `open` variant at `tests/agent/test_regression_diagnostic_persist.py:49-53` adds a `**_: object` catch-all - the shared core signature omits it, and if a call site ever proves to pass extra kwargs, REQ-002's recorded exception keeps that module's fake local and names it in the report.
- Inside the shared auto-init, `executescript(session_ddl())` replaces the `executescript(_SCHEMA_SQL)` call the source fakes embed; the strings are identical by the guard test's equality assertion (REQ-006).
- `reset()` lives on the core base per REQ-002; modules whose today's fake lacks it inherit an uncalled classmethod - the same inert-addition class as `close` / `begin_immediate`.

## Compatibility considerations

- No existing file imports the module before the consolidation documents land, so this commit cannot change any suite outcome (AC-6).
- `PYTHONPATH=scripts uv run lint-imports` is unaffected: `.importlinter` contracts govern `scripts/` layers and this module lives in the test tree (Plan Architecture analysis).
- The module docstring must satisfy `tools/check_docstrings.py` conventions even though `tests/` is not in `tools/check_docstrings_baseline.txt` (Plan Predictable fallout check).

## Security considerations

- No production behavior changes; the module only exists inside the test tree and touches no path outside in-memory SQLite connections.

## Rollback considerations

- This is the unit `shared fixture module with the drift guard`: reverting its commit removes the module and the guard test together and restores the pre-change tree exactly, because no other file was edited in it (Plan Release unit 1 reason).

## Validation plan

- `uv run ruff check tests/agent/_session_test_store.py` and `uv run ruff format --check` are clean.
- `rg -c "^class .*FakeSQLiteHelper" tests/agent/_session_test_store.py` reports 3.
- After the guard test lands (Plan AC-1): `uv run pytest tests/agent/test_agent_session.py -q -k shared_session_ddl_matches_production_schema` passes.
- `git show --stat HEAD` for this commit lists only files under `tests/agent/` that are new or the guard-test append (AC-6).

## Completion criteria

- `tests/agent/_session_test_store.py` exports `SESSION_FIXTURE_DIMS` (new), `session_ddl` (new), `write_lock` (new), `FakeSQLiteHelper` (new), `ResettableFakeSQLiteHelper` (new), `FaultInjectingFakeSQLiteHelper` (new); every copied body matches its source; ruff is clean (REQ-001, REQ-002; AC-1, AC-6).

## Out of Scope

- the per-module consolidation commits (the ten module documents), the private-import removals (the three importer documents), the `rules/coding.md` bullet, and any change to fake semantics such as `begin_immediate` fidelity (Plan Out-of-Scope, `UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-measure the fake-source ranges and the schema anchors against the tree | Completed | — | 2026-12-16 | all cited ranges matched byte-for-byte at HEAD 68dab0f1d; findings recorded in Assumptions |
| 2 | Write the module with the three copied fake shapes and the DDL builder | Completed | — | 2026-12-16 | REQ-001, REQ-002; additive commit |
| 3 | Run ruff and confirm the commit touches no pre-existing test file | Completed | — | 2026-12-16 | ruff/format/mypy green; commit b10c63c30 diff additions-only |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/_session_test_store.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: every cited fake/schema range matched byte-for-byte - no anchor drift. Two body-shape findings recorded in Assumptions: (1) all three resettable modules' `commit` bodies wrap `self._conn.commit()` in `with _write_lock:` while the core-shape source `commit` is unguarded, so `ResettableFakeSQLiteHelper` overrides `commit` with the locked body; (2) `tests/agent/test_tool_round_completion.py` `begin_immediate` lacks the `sqlite3.OperationalError` swallow the shared core carries - inert at baseline (12 passed). Plan validation-plan correction recorded: the out-of-scope fake count is 17 to 7 (not the plan's stale 17 to 3 - three other batches landed fakes in `tests/agent/memory/` since).
- Landed in commit b10c63c30 with the guard test (Phase 2, additive-only: 163 insertions, zero changes to pre-existing test logic). Consumers landed per group: core group debafe837, resettable group b73bf13aa, fault group 27a95de3e, importers 9b68728d8 (the temporary `write_lock as _write_lock` noqa re-export in `tests/agent/test_turn_persistence.py` was removed in that commit as planned).
- Gates: ruff/ruff format/mypy clean on the module; AC-2 greps report no `CREATE TABLE IF NOT EXISTS sessions` and no copied `datetime('now')` DDL in the ten modules; final `run_validation_gates.py --full --base 68dab0f1d` all Pass (diff limited to the fifteen in-scope files).
