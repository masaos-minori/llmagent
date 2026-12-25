## Goal
- Close every leaked fixture and def-local `sqlite3.Connection` in `tests/agent/test_session_message_repo.py` through teardown, bringing the module to 0 `ResourceWarning` lines (Plan row 3; `REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Gated dependency (recorded, proceeded per the owner-recommended option of the cycle): `tools/compute_plan_dependency_order.py` reports this Plan `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; `taudit002` is Frozen with all Execution Status rows Pending. The gate blocks only the shared `tests/rag/ingestion/test_ingester.py` region (document seq 05); this module is untouched by `taudit002`.
- Re-verified this cycle at HEAD `c0fee9eb4`: five `sqlite3.connect(":memory:")` sites at `tests/agent/test_session_message_repo.py:52,:199,:361,:381,:427` (matching the Plan's Step 10 re-anchor list `:52,:199,:361,:381,:427`) and zero `\.close\(\)` hits — matching the row's "no close anywhere in the file" evidence.
- Overlap judgment (frozen Plan Assumptions plus this cycle's check): compatible with the `ltm010` Plan, whose row adds position-row exclusion cases near `TestFetchMessagesAfter` in this file; this document adds teardown closes only. `REQ-001`'s implementation-HEAD re-enumeration covers any connection new cases open if `ltm010` lands first; if this document lands first, `ltm010`'s new cases carry their own close obligations in its scope. No ordering constraint.
- Baselines (Plan Validation plan): 75 standalone `--cov` `ResourceWarning` lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; 58 at the Step 10 re-anchor HEAD `06d7176d1` after `1350d356b` removed leaked connections; re-recorded at the implementation HEAD (`REQ-004`).

## Design decisions
- Plan Design decision D1 (fix by closing, not suppressing); `REQ-002` ownership rule: the `repo` fixture (`:50`) and the fixture at `:427` (the `grouped_repo` fixture named by the Plan step) close their connections after `yield`; the def-local opens at `:199,:361,:381` close in their own def's `finally`.

## Alternatives considered
- Converting the def-local connect patterns into new fixtures — rejected: larger diff than `try/finally` wrappers and not required by `REQ-002`.

## Implementation
### Target file
`tests/agent/test_session_message_repo.py`

### Procedure
1. Enumerate at the implementation HEAD the `sqlite3.connect` sites against close sites (`rg -n 'sqlite3.connect'` vs `rg -n '\.close\(\)'`), classify each site as fixture-owned or def-owned, and record the enumeration in the Execution Status Notes (`REQ-001`).
2. Record the module baseline `uv run pytest tests/agent/test_session_message_repo.py -q --cov=scripts --cov-report=` `ResourceWarning` count (`REQ-004`).
3. Add `conn.close()` to the post-`yield` teardown of every fixture that opens a connection: the `repo` fixture (def `:50`, connect `:52`) and the fixture owning `:427` (the `grouped_repo` fixture; confirm its current name and teardown shape at the implementation HEAD) (`REQ-002`).
4. Wrap the def bodies that open at `:199`, `:361`, and `:381` in `try/finally` with `conn.close()` in the `finally` (each of these defs builds its own connection plus a local `_FakeSQLiteHelper` wrapper); keep the in-def assertions against the still-open connection unchanged (`REQ-002`).
5. Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count via `--collect-only -q` (`AC-1`, `AC-4`).

### Method
- Post-`yield` teardown lines plus per-def `try/finally` wrappers via Edit; no assertion or fixture-signature change (`REQ-006`).

### Details
- The module's local `_FakeSQLiteHelper` (`:37-46`) wraps a connection and provides a no-op `__exit__`; the close must act on the `sqlite3.Connection` itself, not the wrapper, since nothing in the wrapper owns the connection today.

## Compatibility considerations
- Fixture semantics unchanged: pins that assert against a still-open connection during the def keep working (`REQ-002`); behavior of every test unchanged. `tools/check_test_taxonomy.py` and `tools/check_conftest_integrity.py` stay clean (`AC-5`).

## Security considerations
- N/A: test resource teardown only.

## Rollback considerations
- Revert the single commit; the leaked baseline returns.

## Validation plan
- `uv run pytest tests/agent/test_session_message_repo.py -q --cov=scripts --cov-report=` reports 0 `ResourceWarning` lines after edits (Plan Validation plan row 3).
- `uv run pytest tests/agent/test_session_message_repo.py --collect-only -q` def count identical before and after (`AC-4`).
- Filtered full-suite warnings-summary attributes 0 lines to this module (`AC-1`).

## Completion criteria
- All five enumerated sites close in their owning teardown or `finally`, the module's `--cov` run is green with 0 `ResourceWarning` lines, and def count is unchanged.

## Out of Scope
- The other four test modules (documents seq 01, 02, 04, 05), the governance entry (document seq 06), `scripts/agent/session_message_repo.py` (`ltm010`'s scope), `pyproject.toml`, and any `filterwarnings` setting (`REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Enumerate connect vs close sites at the implementation HEAD; record baseline `--cov` count (`REQ-001`, `REQ-004`) | Completed | 20261225-131924 | 20261225-131940 | Gated Plan marker: `compute_plan_dependency_order` reports `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; gate touches only document seq 05's file. Cycle re-verify at `c0fee9eb4`: five sites `:52,:199,:361,:381,:427`, zero closes; baseline era 75, 58 at `06d7176d1` Enumeration re-verified: six sqlite3.connect sites, zero close sites at HEAD. Fixture-owned: repo fixture :52, grouped_repo fixture :427 (name and with-patch generator teardown shape confirmed). Def-owned: :199 (corrupt tool_calls fetch def), :361 (TestStoredUndoFloor def), :381 (_repo_conn static helper returning an open conn, owned by the two TestFetchMessagesConnectionLifecycle defs that call it). Baseline at 20261225-131924: pytest <file> -q --cov=scripts --cov-report= -> 56 passed, 48 warnings, 53 distinct unclosed connections; --collect-only -q -> 56 tests collected |
| 2 | Add fixture teardown closes (`:52`, `:427`) and `try/finally` closes (`:199,:361,:381`) (`REQ-002`) | Completed | 20261225-131940 | 20261225-132040 | Gated Plan marker carried (see step 1 Notes) conn.close() added after the patch-scope yield in both fixtures (repo, grouped_repo). Def-local try/finally closes added at the corrupt tool_calls def and the TestStoredUndoFloor def, assertions against the still-open conn kept inside the try. Deviation: :381 is a _repo_conn static helper, not a def-local open; the close lives in try/finally at the two defs that consume the returned conn (each closes the conn it owns) |
| 3 | Re-run module: 0 `ResourceWarning` lines, unchanged def count (`AC-1`, `AC-4`) | Completed | 20261225-135833 | 20261225-135833 | Gated Plan marker carried (see step 1 Notes) After edits: pytest <file> -q -> 56 passed, 0 warnings; --cov=scripts run -> 56 passed, 0 ResourceWarning lines; plugin audit TOTAL CONNECTS=53 STILL_OPEN=0; --collect-only -q 56 tests collected (unchanged, AC-4); ruff format/check clean. Row 3 stays In Progress until the end-of-batch full-suite run |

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
- **Related target files**: `tests/agent/test_session_message_repo.py`
