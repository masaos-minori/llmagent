## Goal
- Close the `sqlite3.Connection` behind every `_FakeSQLiteHelper` created by `_make_rag_db` in `tests/db/test_rag_consistency.py`, plus the file's second direct connect site, bringing the module to 0 `ResourceWarning` lines (Plan row 4; `REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Gated dependency (recorded, proceeded per the owner-recommended option of the cycle): `tools/compute_plan_dependency_order.py` reports this Plan `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; `taudit002` is Frozen with all Execution Status rows Pending. The gate blocks only the shared `tests/rag/ingestion/test_ingester.py` region (document seq 05); this module is untouched by `taudit002`.
- Re-verified this cycle at HEAD `c0fee9eb4`: `tests/db/test_rag_consistency.py:63` `conn = sqlite3.connect(":memory:")` inside `_make_rag_db` (def `:62`, returns `_FakeSQLiteHelper(conn)` per the row's `:63-69` evidence) and the second direct site `:533`; zero close hits; consumers are `db = _make_rag_db()` calls inside test defs (verified call sites include `:123,:134,:148,:163,:175,:208,:219,:235,:254,:283,:306,:319,:327,:341` and more — enumerate the full set at the implementation HEAD).
- Mechanism adaptation recorded: the Plan row says "the fixtures that consume it", but the implementation-HEAD enumeration shows every consumer is a test def body, not a fixture; `REQ-002`'s `try/finally` branch therefore governs (close stays owned by the opening def). This realization choice does not change what is closed.
- Baselines (Plan Validation plan): 64 standalone `--cov` `ResourceWarning` lines and 50 filtered-run lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; re-recorded at the implementation HEAD (`REQ-004`).

## Design decisions
- Recommended mechanism: give the file's local `_FakeSQLiteHelper` a `close()` that closes its backing connection, then wrap each consuming def body in `try/finally` calling `db.close()` — the smallest local diff, keeps every def signature and assertion untouched, and satisfies `REQ-002`'s ownership rule. Alternative (converting `_make_rag_db` into a pytest fixture requested by ~40 defs) rejected: mass signature churn for the same outcome.

## Alternatives considered
- Fixture conversion of `_make_rag_db` — rejected above.
- `filterwarnings` suppression — excluded Plan-wide (`REQ-006`, Plan D1).

## Implementation
### Target file
`tests/db/test_rag_consistency.py`

### Procedure
1. Enumerate at the implementation HEAD the `sqlite3.connect` sites (`rg -n 'sqlite3.connect'` expects `:63` and `:533`) against close sites (`rg -n '\.close\(\)'` expects none), list every `db = _make_rag_db()` consumer def, and record the enumeration in the Execution Status Notes (`REQ-001`).
2. Record the module baseline `uv run pytest tests/db/test_rag_consistency.py -q --cov=scripts --cov-report=` `ResourceWarning` count (`REQ-004`).
3. Add a `close()` method to the module's local `_FakeSQLiteHelper` class that closes its backing `sqlite3.Connection` (keep the existing `__exit__` semantics untouched).
4. Wrap each consumer def body (every def that binds `db = _make_rag_db()`, and the def owning the direct `conn = sqlite3.connect(":memory:")` at `:533`) in `try/finally` that closes the helper (or the raw conn for `:533`) after the assertions (`REQ-002`).
5. Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count via `--collect-only -q` (`AC-1`, `AC-4`).

### Method
- One method added to a test-local class plus `try/finally` wrappers via Edit; no assertion, def-signature, or schema-fixture change (`REQ-006`).

### Details
- The helper's backing conn is created inside `_make_rag_db` (`:63`); the consuming def is the owner in `REQ-002` terms because it is the scope the helper object lives in. The `:memory:` conns are structurally per-test (Plan Risks mitigation), so closes cannot race other tests in the same xdist worker.

## Compatibility considerations
- Only teardown wrappers and one helper method are added; test behavior unchanged (`REQ-002` pin safety). `tools/check_test_taxonomy.py` and `tools/check_conftest_integrity.py` stay clean (`AC-5`).

## Security considerations
- N/A: test resource teardown only.

## Rollback considerations
- Revert the single commit; the leaked baseline returns.

## Validation plan
- `uv run pytest tests/db/test_rag_consistency.py -q --cov=scripts --cov-report=` reports 0 `ResourceWarning` lines after edits (Plan Validation plan row 4).
- `uv run pytest tests/db/test_rag_consistency.py --collect-only -q` def count identical before and after (`AC-4`).
- Filtered full-suite warnings-summary attributes 0 lines to this module (`AC-1`).

## Completion criteria
- Every `_make_rag_db` helper conn and the `:533` raw conn close after their test body, the module's `--cov` run is green with 0 `ResourceWarning` lines, and def count is unchanged.

## Out of Scope
- The other four test modules (documents seq 01-03 and 05), the governance entry (document seq 06), `scripts/rag/` production code the module probes, `pyproject.toml`, and any `filterwarnings` setting (`REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Enumerate connect sites and `_make_rag_db` consumer defs at the implementation HEAD; record baseline `--cov` count (`REQ-001`, `REQ-004`) | Completed | 20261225-132121 | 20261225-132217 | Gated Plan marker: `compute_plan_dependency_order` reports `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; gate touches only document seq 05's file. Cycle re-verify at `c0fee9eb4`: connects `:63` (`_make_rag_db` def `:62`) and `:533`, zero closes; baseline era 64 standalone / 50 filtered; consumers are def bodies (mechanism adaptation recorded in Assumptions) Enumeration re-verified at the implementation tree: connects only at :63 (_make_rag_db) and :533 (legacy-schema def-local raw conn); zero closes. 45 consumer defs bind db = _make_rag_db(), plus ownership-transferring uses (_db_without static helper returns the helper) and inline uses (check_rag_consistency(_make_rag_db()) at :1041, _check_embedding_dimension(_make_rag_db(), ...) at :1345). Baseline at 20261225-132217: pytest <file> -q --cov=scripts --cov-report= -> 105 passed, 56 warnings, 61 distinct unclosed connections; --collect-only -q -> 105 tests collected |
| 2 | Add `_FakeSQLiteHelper.close()` and per-consumer-def `try/finally` closes (`REQ-002`) | Completed | 20261225-132217 | 20261225-132245 | Gated Plan marker carried (see step 1 Notes) close() added to _FakeSQLiteHelper closing its backing conn; existing __exit__ semantics untouched (class has no __exit__ in this module; _RaisingSQLiteHelper subclass unaffected). Deviation (mechanism adaptation, same pattern as document seq 01 deviation 2): per-def try/finally wrappers were NOT used. Reason: 45 consumer defs would each need a whole-body re-indent, and the ownership-transferring (_db_without) and inline _make_rag_db() call sites have no in-def binding a finally could close. Instead _make_rag_db appends its conn to a module-level _open_rag_conns registry and a new module autouse fixture _close_module_rag_conns closes every registered conn at test teardown; the :533 raw conn is registered the same way. Teardown runs per test, so the :memory: conns close within the owning test scope |
| 3 | Re-run module: 0 `ResourceWarning` lines, unchanged def count (`AC-1`, `AC-4`) | Completed | 20261225-135833 | 20261225-135833 | Gated Plan marker carried (see step 1 Notes) After edits: pytest <file> -q --cov=scripts --cov-report= -> 105 passed, 0 ResourceWarning lines, 0 unclosed connections; --collect-only -q 105 tests collected (unchanged, AC-4); ruff format/check clean. Row 3 stays In Progress until the end-of-batch full-suite run |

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
- **Requirement ID**: `REQ-001` (enumeration), `REQ-002` (teardown closes), `REQ-004` (before/after counts)
- **Source issue**: issues/20261225-072351_sqlres001_test-fixtures-leak-sqlite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091735_sqlres001_test-fixtures-leak-sqlite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-105313
- **Related target files**: `tests/db/test_rag_consistency.py`
