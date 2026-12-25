## Goal
- Close every leaked `DedupStore` handle and def-local `sqlite3.Connection` in `tests/mcp_servers/test_mcp_dispatch.py` through fixture teardown, so the module contributes 0 `ResourceWarning` lines (Plan row 1; `REQ-001`, `REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Gated dependency (recorded, proceeded per the owner-recommended option of the cycle): `tools/compute_plan_dependency_order.py` reports this Plan `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; `taudit002` is Frozen with all Execution Status rows Pending. The block is on `tests/rag/ingestion/test_ingester.py` only (document seq 05); this module shares no file with `taudit002`, so the gate does not constrain this document's edits beyond the suite-wide recount in Plan Phase 6.
- Re-verified this cycle at HEAD `c0fee9eb4`: eight `DedupStore(` constructions at `tests/mcp_servers/test_mcp_dispatch.py:684,:725,:764,:1146,:1214,:1826,:1942,:2057` (matching the frozen Background list); `sqlite3.connect` at `:97` (closed in its `finally`, Plan-corrected), `:1414` (never closed) and `:1453` (closed at `:1458`); `:1211` closes the bound store then `:1214` rebinds a new unclosed one; `:1359` sets `mod._dedup_store = None` with no close; the first `durable` fixture (`:679`) closes its own `store` after `yield` (`store.close()` before monkeypatch restoration — the ordering precedent the new teardowns reuse); `tests/mcp_servers/conftest.py` close block now reads `yield` + `opened = dispatch_mod._dedup_store` at `:96` through `opened.close()` at `:99` (was cited `:94-97`).
- Fixture teardown ordering (frozen Plan Assumption): a fixture that requests `monkeypatch` runs its post-`yield` teardown before `monkeypatch` restores patched attributes, so closing the bound store after `yield` happens before restoration — no change to `tests/mcp_servers/conftest.py`.
- Baselines (Plan Validation plan): 110 standalone `--cov` `ResourceWarning` lines and 94 filtered-run lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; `REQ-004` re-records both counts at the implementation HEAD before editing.

## Design decisions
- Plan Design decision D2: one teardown close of the store currently bound to `dispatch_mod._dedup_store` per affected fixture (covers test-replaced and lazily re-opened handles uniformly), extended to close replaced handles at mid-test rebinding/nulling sites (`:1214`, `:1359`). The teardown sets `dispatch_mod._dedup_store = None` after closing, mirroring `tests/mcp_servers/conftest.py:96-99` to avoid double closes across conftest and test fixtures.

## Alternatives considered
- Closing each replaced handle only at its replacement site (12 edits, fragile against future replacements) — rejected per the Plan (D2).

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`

### Procedure
1. Enumerate at the implementation HEAD every `DedupStore(` construction, `dispatch_mod._dedup_store` rebinding/nulling, and def-local `sqlite3.connect` whose handle is not closed (`rg -n 'DedupStore\('`, `rg -n '_dedup_store ='`, `rg -n 'sqlite3.connect'` against `rg -n '\.close\(\)'`), optionally confirmed with a `PYTHONTRACEMALLOC=10` per-module run; record the enumeration in the Execution Status Notes (`REQ-001`).
2. Record the module's baseline `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q --cov=scripts --cov-report=` `ResourceWarning` count (`REQ-004`).
3. In each affected class fixture that binds `dispatch_mod._dedup_store` (`durable` at `:679`, the lease fixture at `:718`, the capability fixture at `:1146`, and the later `durable` fixtures at `:1826,:1942,:2057` — confirm the fixture boundaries at the implementation HEAD), insert after `yield` and before the fixture's existing own-store close: close the store currently bound to `dispatch_mod._dedup_store` when it is not the fixture's already-closed own store, then set `dispatch_mod._dedup_store = None` (the conftest pattern; `DedupStore.close` at `scripts/shared/mcp_dedup.py:368`) (`REQ-003`).
4. At the mid-test sites, close the handle being replaced or nulled: before the rebinding at `:764` and `:1214`, close the currently bound store (or confirm it was already closed at `:1211`); at `:1359` close the bound store before setting it to `None`; production lazy re-opens via `scripts/mcp_servers/dispatch.py:222` are covered by the step-3 teardown close of whatever is bound at teardown time (`REQ-003`).
5. Add `raw.close()` for the def-local connection opened at `:1414` (wrap the def tail in `try/finally`; the `:1453` site is already closed), and close any additional unclosed def-local connect found by the step-1 enumeration (`REQ-002` ownership rule: the opening def or fixture closes).
6. Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count via `uv run pytest tests/mcp_servers/test_mcp_dispatch.py --collect-only -q` (`AC-1`, `AC-4`).

### Method
- Fixture post-`yield` insertions plus two site-local closes via Edit; no assertion, def signature, or `tests/mcp_servers/conftest.py` change (`REQ-006`).

### Details
- The `store.close()` already present in the `durable` fixture teardown (`:709` region) closes the fixture's own store; the new teardown clause acts on the currently bound store, so test-replaced handles (`:764`, `:1214`) and lazily re-opened stores (production lazy open at `scripts/shared/mcp_dedup.py:154` through `scripts/mcp_servers/dispatch.py:222`) are both caught (`REQ-003`).
- Setting `dispatch_mod._dedup_store = None` after closing is required: production code re-opens lazily by design, and a closed-but-still-bound store would be re-opened mid-teardown (Plan Risks mitigation).

## Compatibility considerations
- Fixture defs and assertions are untouched; only teardown code and `try/finally` wrappers are added (Plan D1 compatibility note). Existing close sites (`:1211`, `:1458`, fixture own-store closes) stay as they are.
- `tools/check_conftest_integrity.py` and `tools/check_test_taxonomy.py` must still report no findings (`AC-5`); the module keeps its existing taxonomy classification.

## Security considerations
- N/A: test resource teardown only.

## Rollback considerations
- Revert the single commit; the leaked-handle baseline returns.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q --cov=scripts --cov-report=` reports 0 `ResourceWarning` lines after edits (Plan Validation plan row 1).
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py --collect-only -q` def count identical before and after (`AC-4`).
- Filtered full-suite warnings-summary attributes 0 lines to this module (`AC-1`); Plan Phase 6 (document seq 06 context) records the suite-wide drop.

## Completion criteria
- The module's enumerated leak sites all close in owning teardowns, per-module `--cov` run is green with 0 `ResourceWarning` lines, def count unchanged, and the Plan gates report no findings.

## Out of Scope
- The other four test modules (documents seq 02-05), the governance entry (document seq 06), `tests/mcp_servers/conftest.py` (already closes its own store), `scripts/shared/mcp_dedup.py`, `scripts/mcp_servers/dispatch.py`, `pyproject.toml`, and any `filterwarnings` setting (`REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Enumerate leaked `DedupStore` handles, rebinding/nulling sites, and def-local connects at the implementation HEAD; record baseline `--cov` count (`REQ-001`, `REQ-004`) | Completed | 20261225-125643 | 20261225-130153 | Gated Plan marker: `compute_plan_dependency_order` reports `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; gate touches only document seq 05's file. Cycle re-verify at `c0fee9eb4`: sites `:684,:725,:764,:1146,:1214,:1826,:1942,:2057`; unclosed raw conn `:1414`; null-without-close `:1359`; baseline era 110 standalone / 94 filtered Enumeration re-verified at the implementation tree: 8 DedupStore constructions, 4 fixture teardowns closing only their own handle, monkeypatch-rebinding sites, 2 lazily re-opened raw handles, 2 def-local sqlite3.connect sites (both already closed in-body). Baseline recorded at 20261225-125651: pytest <file> -q --cov=scripts --cov-report= -> 223 passed, 99 warnings, 105 distinct 'unclosed database' connections; --collect-only -q -> 223 tests collected |
| 2 | Add teardown closes of the bound store per D2, site closes at `:764`/`:1214`/`:1359`, and `raw.close()` for `:1414` (`REQ-003`) | Completed | 20261225-130153 | 20261225-131413 | Gated Plan marker carried (see step 1 Notes) Edits: 4 fixture post-yield teardown clauses (close the currently bound handle when it is not the fixture's own store, then set dispatch_mod._dedup_store = None) at the durable/short_lease/git-durable/dry-run fixtures; the capability def's finally gained the same clause; site close added before the null-without-close rebinding. Deviation 1 (measured cause): the prescribed teardown-only pattern did NOT reach 0 warnings - a diagnostic plugin (sqlite3.connect + DedupStore.close tracing) showed 105 still-open connections, every one created by tests/mcp_servers/conftest.py:91 _emulate_dedup_bootstrap -> dispatch.configure_dedup, close_attempted=False; fixture finalization order puts monkeypatch restoration after the autouse bootstrap teardown, so the bootstrap store is orphaned whenever a test rebinds or nulls the module attribute. Deviation 2 (fix in this module only, conftest.py untouched per Out of Scope): new module-level autouse fixture _close_bootstrap_dedup_store captures dispatch_mod._dedup_store at setup (before any test fixture rebinds it) and closes it at teardown. Deviation 3: the raw sqlite3.connect sites (def-local, one already closed) needed no change - both def-local conns close in-body and the diagnostic run reported 0 open conns after the fixture edits |
| 3 | Re-run module: 0 `ResourceWarning` lines, unchanged def count (`AC-1`, `AC-4`) | Completed | 20261225-135833 | 20261225-135833 | Gated Plan marker carried (see step 1 Notes) After edits: pytest <file> -q -> 223 passed, 1 warning (the pre-existing fastapi StarletteDeprecationWarning), 0 'unclosed database' connections; --cov=scripts run 223 passed, 1 warning, 0 ResourceWarning lines; plugin audit TOTAL CONNECTS=601 STILL_OPEN=0; --collect-only -q 223 tests collected (unchanged, AC-4); ruff format/check clean. Row 3 stays In Progress until the end-of-batch full-suite run |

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
- **Requirement ID**: `REQ-001` (enumeration), `REQ-003` (dispatch-store teardown closes), `REQ-004` (before/after counts)
- **Source issue**: issues/20261225-072351_sqlres001_test-fixtures-leak-sqlite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091735_sqlres001_test-fixtures-leak-sqlite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-105313
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`
