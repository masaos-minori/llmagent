## Goal
- Close the leaked fixture and def-local `sqlite3.Connection` objects in `tests/agent/test_agent_session.py` through fixture teardown and `try/finally`, bringing the module to 0 `ResourceWarning` lines (Plan row 2; `REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Gated dependency (recorded, proceeded per the owner-recommended option of the cycle): `tools/compute_plan_dependency_order.py` reports this Plan `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; `taudit002` is Frozen with all Execution Status rows Pending. The gate blocks only the shared `tests/rag/ingestion/test_ingester.py` region (document seq 05); this module is untouched by `taudit002`.
- Re-verified this cycle at HEAD `c0fee9eb4`: ten `sqlite3.connect` sites at `tests/agent/test_agent_session.py:53,:204,:224,:415,:527,:598,:604,:629,:635,:649` (matching the frozen row list); exactly one close hit in the file — `conn.close()` at `:210` inside the `finally` of the def that opens at `:204`; the `session` fixture def at `:51` opens `conn = sqlite3.connect(":memory:")` at `:53` (the tracemalloc-identified 45-trace leak).
- Overlap judgment (frozen Plan Assumptions plus this cycle's check): compatible with the `ltm010` Plan, whose row modifies `TestMemoryFinalizedMarker` in this file to start real sessions; this document adds teardown closes only and re-enumerates at the implementation HEAD, so an earlier or later `ltm010` landing does not invalidate the procedure (no ordering constraint).
- Baselines (Plan Validation plan): 80 standalone `--cov` `ResourceWarning` lines and 61 filtered-run lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; re-recorded at the implementation HEAD (`REQ-004`).

## Design decisions
- Plan Design decision D1 (fix by closing, not suppressing). Fixture-scoped `:memory:` connections are structurally per-fixture (Plan Risks mitigation), so a post-`yield` close in the `session` fixture is safe under `-n logical`; def-local opens close in their own def via `try/finally` (`REQ-002` ownership rule).

## Alternatives considered
- Routing every open through a shared module-level cleanup registry — rejected: `REQ-002` pins close ownership to the fixture or def that opened the connection (no cross-def shared close under `-n logical`).

## Implementation
### Target file
`tests/agent/test_agent_session.py`

### Procedure
1. Enumerate at the implementation HEAD the `sqlite3.connect` sites against close sites (`rg -n 'sqlite3.connect'` vs `rg -n '\.close\(\)'`) and record the pairing (expected: nine unclosed sites out of ten, `:204` covered by `:210`) in the Execution Status Notes (`REQ-001`).
2. Record the module baseline `uv run pytest tests/agent/test_agent_session.py -q --cov=scripts --cov-report=` `ResourceWarning` count (`REQ-004`).
3. In the `session` fixture (def `:51`), add `conn.close()` in its post-`yield` teardown (record the fixture's current teardown shape at the implementation HEAD) (`REQ-002`).
4. For each def-local open among `:224,:415,:527,:598,:604,:629,:635,:649`, wrap the def's use of the connection in `try/finally` with `conn.close()` in the `finally`; the `:598,:604,:629,:635` cluster needs its enclosing structure confirmed at the implementation HEAD (verify whether one def or several defs own each connection) and each owning def closes its own connection (`REQ-002`).
5. Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count via `--collect-only -q` (`AC-1`, `AC-4`).

### Method
- Post-`yield` teardown line plus per-def `try/finally` wrappers via Edit; no assertion or fixture-signature change (`REQ-006`).

### Details
- The `session` fixture wires `AgentSession` to the in-memory DB (`:51-58`); closing `conn` after the test body keeps every in-def assertion against a still-open connection working (`REQ-002` pin safety).

## Compatibility considerations
- Only teardown and `try/finally` wrappers are added; behavior of every test is unchanged (`REQ-003` class effect: none — the module's assertions never run after teardown). `tools/check_test_taxonomy.py` and `tools/check_conftest_integrity.py` stay clean (`AC-5`).

## Security considerations
- N/A: test resource teardown only.

## Rollback considerations
- Revert the single commit; the leaked baseline returns.

## Validation plan
- `uv run pytest tests/agent/test_agent_session.py -q --cov=scripts --cov-report=` reports 0 `ResourceWarning` lines after edits (Plan Validation plan row 2).
- `uv run pytest tests/agent/test_agent_session.py --collect-only -q` def count identical before and after (`AC-4`).
- Filtered full-suite warnings-summary attributes 0 lines to this module (`AC-1`).

## Completion criteria
- Every enumerated unclosed site closes in its owning fixture teardown or def `finally`, the module's `--cov` run is green with 0 `ResourceWarning` lines, and def count is unchanged.

## Out of Scope
- The other four test modules (documents seq 01 and 03-05), the governance entry (document seq 06), `scripts/agent/session.py` and `scripts/agent/session_message_repo.py` (`ltm010`'s scope), `pyproject.toml`, and any `filterwarnings` setting (`REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Enumerate connect vs close sites at the implementation HEAD; record baseline `--cov` count (`REQ-001`, `REQ-004`) | Completed | 20261225-131514 | 20261225-131530 | Gated Plan marker: `compute_plan_dependency_order` reports `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; gate touches only document seq 05's file. Cycle re-verify at `c0fee9eb4`: ten sites `:53,:204,:224,:415,:527,:598,:604,:629,:635,:649`, single close `:210`; baseline era 80 standalone / 61 filtered Pairing re-verified: ten sqlite3.connect sites, only the def at :204 closed its conn (:210); nine unclosed. Baseline at 20261225-131514: pytest <file> -q --cov=scripts --cov-report= -> 61 passed, 66 warnings, 72 distinct unclosed connections; --collect-only -q -> 61 tests collected. Leak attribution by connect-tracing plugin: 51 from the session fixture :53, 8+8 from the concurrency patch lambdas (:598,:629 fired per helper call, 8 each), 1 each from :224 (via two defs), :527, :649; the :415 def-local conn also never closed |
| 2 | Add `conn.close()` to the `session` fixture teardown and `try/finally` closes to the eight def-local sites (`REQ-002`) | Completed | 20261225-131530 | 20261225-131838 | Gated Plan marker carried (see step 1 Notes) session fixture: conn.close() after the patch-scope yield (fixture shape kept: with-patch generator). Def-local try/finally closes added at the corrupted-tool_calls def and TestListSessions.test_returns_empty_list_when_no_sessions, and around the final COUNT query. Deviation: the two concurrency defs open a NEW connection per SQLiteHelper call inside patch side_effect lambdas (8 conns each), so a single def-local try/finally cannot own them; the lambdas became tracked factory defs (_helper appends each conn to an opened list) with a try/finally closing every tracked conn. Deviation: _make_exploding now returns (factory, conn) and its two call sites hold the conn in a try/finally - the helper alone could not close it without breaking the patch scope |
| 3 | Re-run module: 0 `ResourceWarning` lines, unchanged def count (`AC-1`, `AC-4`) | Completed | 20261225-135833 | 20261225-135833 | Gated Plan marker carried (see step 1 Notes) After edits: pytest <file> -q -> 61 passed, 0 warnings; --cov=scripts run -> 61 passed, 0 ResourceWarning lines; plugin audit TOTAL CONNECTS=74 STILL_OPEN=0; --collect-only -q 61 tests collected (unchanged, AC-4); ruff format/check clean. Row 3 stays In Progress until the end-of-batch full-suite run |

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
- **Related target files**: `tests/agent/test_agent_session.py`
