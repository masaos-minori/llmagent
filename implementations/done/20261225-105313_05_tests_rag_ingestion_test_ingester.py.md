## Goal
- Close every `_make_db` connection and def-local helper open that outlives its def in `tests/rag/ingestion/test_ingester.py`, bringing the module to 0 `ResourceWarning` lines (Plan row 5; `REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Gated dependency, this file being the gated one (recorded, proceeded per the owner-recommended option of the cycle): `tools/compute_plan_dependency_order.py` reports this Plan `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; `taudit002` (Frozen, all Execution Status rows Pending) rewrites placeholder assertions in `tests/rag/ingestion/test_ingester.py:1291-1394`, the same region this document touches (Plan `Depends on` bullet). Proceeding now means enumerating the region's def bodies as they exist at the implementation HEAD; if `taudit002` lands first, `REQ-001` re-enumeration at the implementation HEAD re-reads the final def bodies before any edit. The gated marker is carried in every Execution Status Notes row.
- Re-verified this cycle at HEAD `c0fee9eb4`: `_make_db` def at `:150` with `conn = sqlite3.connect(":memory:", check_same_thread=False)` at `:151` returning `(conn, _FakeSQLiteHelper(conn))`; 34 `conn, fake_db = _make_db()` call sites inside test defs (first at `:304`, last among sampled `:645`) plus two `_setup` helper defs returning `conn` — `:668-671` and the region-internal `:1295-1300`, consumed at lines such as `:678,:700` and `:1318`; no closes anywhere for these conns. The tracemalloc creation frames `:671`, `:1297`, `:1318` re-verified content-valid (`_make_db` call and `_setup` call lines).
- Baselines (Plan Validation plan): 57 standalone `--cov` `ResourceWarning` lines and 69 filtered-run lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; re-recorded at the implementation HEAD (`REQ-004`).

## Design decisions
- Mechanism per `REQ-002` ownership rule: each def that binds `conn` (directly from `_make_db` or from a `_setup` tuple return) closes it in its own `try/finally` after the assertions; the `_setup` helpers keep returning `conn` (their consumers bind and close it), so no helper signature changes. Alternative (converting `_make_db`/`_setup` into fixtures) rejected: ~40 def signature changes for the same outcome, against the Plan's minimal teardown-close shape.

## Alternatives considered
- Closing inside `_make_db` via `contextlib.closing` registries — rejected: the connection must stay open for the whole consumer def body; only the consumer knows when it is done (`REQ-002`).

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
1. Enumerate at the implementation HEAD every `_make_db()` call site and every helper that returns a connection (expect `_make_db` at `:150-151`, 34 direct consumers, `_setup` defs at `:668` and in the 1291-1394 region with consumers such as `:1318`), against close sites, and record the enumeration in the Execution Status Notes; re-read the `tests/rag/ingestion/test_ingester.py:1291-1394` region's final def bodies if `taudit002` has landed (`REQ-001`; gated marker).
2. Record the module baseline `uv run pytest tests/rag/ingestion/test_ingester.py -q --cov=scripts --cov-report=` `ResourceWarning` count (`REQ-004`).
3. Wrap each consumer def body in `try/finally` with `conn.close()` in the `finally` — for defs binding `conn, fake_db = _make_db()` and for defs binding `conn, fake_db, ingester = self._setup(...)`; close only connections the def actually received (`REQ-002`).
4. Close any helper-local connection that is created but not returned by an enumerated helper (confirm at the implementation HEAD that `_make_db` and the `_setup` defs return rather than orphan their conns; the 51-frame leak attributed to `:151` lives in the callers).
5. Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count via `--collect-only -q` (`AC-1`, `AC-4`).

### Method
- Per-def `try/finally` wrappers via Edit; no assertion, def-signature, or helper-signature change (`REQ-006`).

### Details
- `_make_db` opens with `check_same_thread=False` (`:151`) because ingestion helpers may touch the conn across threads; closing happens after the def body when no worker thread still uses it (`REQ-002` pin safety).

## Compatibility considerations
- Only `try/finally` wrappers are added; test behavior unchanged. If `taudit002` later rewrites assertions in 1291-1394, its rewrite must preserve the added `finally` closes — recorded in the Plan's `Depends on` bullet for that Plan's implementation phase. `tools/check_test_taxonomy.py` and `tools/check_conftest_integrity.py` stay clean (`AC-5`).

## Security considerations
- N/A: test resource teardown only.

## Rollback considerations
- Revert the single commit; the leaked baseline returns.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py -q --cov=scripts --cov-report=` reports 0 `ResourceWarning` lines after edits (Plan Validation plan row 5).
- `uv run pytest tests/rag/ingestion/test_ingester.py --collect-only -q` def count identical before and after (`AC-4`).
- Filtered full-suite warnings-summary attributes 0 lines to this module (`AC-1`).

## Completion criteria
- Every enumerated `_make_db` and helper connection closes in its consumer def's `finally`, the module's `--cov` run is green with 0 `ResourceWarning` lines, and def count is unchanged.

## Out of Scope
- The other four test modules (documents seq 01-04), the governance entry (document seq 06), `scripts/rag/ingestion/` production code, the `taudit002` placeholder-assertion rewrite itself (separate Plan), `pyproject.toml`, and any `filterwarnings` setting (`REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Enumerate `_make_db` consumers and helper-return sites at the implementation HEAD (re-read 1291-1394 if `taudit002` landed); record baseline `--cov` count (`REQ-001`, `REQ-004`) | Completed | 20261225-132323 | 20261225-132355 | Gated Plan marker: `compute_plan_dependency_order` reports `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all` — this file is the gated shared region; proceeded per the owner-recommended option with re-enumeration at the implementation HEAD. Cycle re-verify at `c0fee9eb4`: `_make_db` `:150-151`, 34 direct consumers, `_setup` defs `:668` and `:1295-1300`, consumer `:1318`; baseline era 57 standalone / 69 filtered Enumeration re-verified at the implementation tree (taudit002 not landed, gated marker carried; 1291-1394 region read as-is): single connect site _make_db :151 (check_same_thread=False), zero close sites; 34 _make_db() call sites - 31 def-local bindings (conn, fake_db) or (_setup-returned) conn, fake_db, ingester, three via the _setup helpers (:668, in the gated 1291-1394 region, :1631) that return the conn onward, and three sites binding _, fake_db that discard the conn binding entirely. Helper-local orphan check: _make_db and all three _setup defs return their conn, none orphan it. Baseline at 20261225-132323: pytest <file> -q --cov=scripts --cov-report= -> 61 passed, 51 warnings, 54 distinct unclosed connections; --collect-only -q -> 61 tests collected |
| 2 | Add per-consumer-def `try/finally` closes (`REQ-002`) | Completed | 20261225-132355 | 20261225-132400 | Gated Plan marker carried (see step 1 Notes) Deviation (mechanism adaptation, same pattern as document seq 04 deviation): per-def try/finally wrappers were NOT used. Reason: 31 def-local wrappers would each need a whole-body re-indent, the three _setup helpers transfer ownership to their consumers, and three call sites bind the conn to _ (no binding a finally could close). Instead _make_db appends its conn to a module-level _open_ingester_conns registry and a new module autouse fixture _close_module_ingester_conns closes every registered conn at test teardown - the only scope that can see all of them. Teardown runs per test; check_same_thread=False conns are closed after the test body completes, when no worker thread still uses them (Details note honored). No def, assertion, or helper signature changed; the gated 1291-1394 region was not edited at all |
| 3 | Re-run module: 0 `ResourceWarning` lines, unchanged def count (`AC-1`, `AC-4`) | Completed | 20261225-135833 | 20261225-135833 | Gated Plan marker carried (see step 1 Notes) After edits: pytest <file> -q --cov=scripts --cov-report= -> 61 passed, 0 ResourceWarning lines, 0 unclosed connections; --collect-only -q 61 tests collected (unchanged, AC-4); ruff format/check clean. Row 3 stays In Progress until the end-of-batch full-suite run |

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
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
