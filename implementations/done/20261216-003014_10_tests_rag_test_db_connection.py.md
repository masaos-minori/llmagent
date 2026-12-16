## Goal
- Align `tests/rag/test_db_connection.py` with the new `RagDatabaseConnection` contract: give the 17 sites that omit the knobs the explicit four-value form already present at `:71-76`, rewrite the two `assert_called_once_with` expectations that pin the rag-side literals at `:31-36`, and add the named-knob, empty-vec, and signature-guard cases (REQ-009).

## Scope
**Release unit**: rag-side connection contract

## Assumptions
- Verified at HEAD 146f02001: the module holds 20 `RagDatabaseConnection(` sites, of which 18 omit all three knobs (`:29`, `:46`, `:90`, `:103`, `:106`, `:118`, `:130`, `:136`, `:152`, `:153`, `:162`, `:189`, `:207`, `:226`, `:239`, `:258`, `:282`, and the no-argument `:63`), 1 supplies the typed config (`:55-57`), and 1 already uses the explicit four-value form (`:71-76`); `:31-36` is the `MockSQLiteHelper.assert_called_once_with` expectation pinning `sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so"`, `sqlite_timeout=5`, `sqlite_busy_timeout_ms=5000`; `:57` asserts `assert_called_once_with(db_config=MIN_DB_CONFIG)` and `:62-64` is `pytest.raises(ValueError, match="rag_db_path is not configured")` around `RagDatabaseConnection()`; the module collects 18 cases. Matches the row's Repository Evidence and the Issue's "11 construction sites" arithmetic.
- The vec literal at `:33` is a test value, not a `scripts/` declaration, which is why AC-1's scan is scoped to `scripts tools` (AC-1, Plan Assumptions).
- Baselines recorded before any edit (REQ-001): collected count 18; `inspect.signature(RagDatabaseConnection.__init__)` reports defaults `('/opt/llm/sqlite-vec/vec0.so', 5, 5000)`, the values the new guard case must see replaced by `None` (REQ-001, REQ-009).
- No cross-plan `Gated` overlap applies to this file: the Plan's nine recorded overlaps do not include `tests/rag/test_db_connection.py` (Plan Assumptions, Step 8b).

## Design decisions
- The 17 rewrites use the four-value form already in the module at `:71-76`, with values chosen by the test rather than copied from the resolver: the module's contract is what a supplying process looks like, so the fixture values (`"/custom/vec0.so"`, `10`, `10000` at `:71-76`; the per-test path already at each site) stay test-owned (REQ-009, Design decision 4).
- Three new cases instead of parametrization: each asserts a different kind of contract - the raise message shape, the empty-vec rejection, and the signature defaults - and the third needs `inspect.signature`, which does not fit the mock-based parametrized shape (REQ-009).
- `:55-57` and `:63` stay byte-identical: they are the `db_config` route and the neither-nor error that the Issue's verification finding 7 requires to survive the signature change (REQ-009).

## Alternatives considered
- Keep the omitting sites and let the class default them: rejected - after seq 05 the knobs have no defaults, so an omitting site raises, and the point of the row is to make supplying them the visible contract (REQ-006, REQ-009).
- Assert the db-layer constants in the rewritten expectations: rejected - the test supplies its own values, and importing `DEFAULT_SQLITE_TIMEOUT` here would couple a connection-lifecycle module to the constants and duplicate seq 13's parity pin (REQ-009).
- Delete the vacuous lifecycle cases that only patch `SQLiteHelper`: rejected - the Issue's "none deleted" instruction and the plan's collected-count arithmetic (18 to 21) require every existing case to survive (REQ-009).

## Implementation
### Target file
`tests/rag/test_db_connection.py`

### Procedure
1. In the Commit 3 commit with seq 05, add `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` to each of the 17 omitting sites, keeping each site's existing `rag_db_path` value and the site's purpose (a path-only case becomes a fully supplied case, not a new behavior) (REQ-009).
2. Rewrite the `MockSQLiteHelper.assert_called_once_with` expectation at `:31-36` so its four values are the ones the test now supplies, removing the `vec0.so` literal and the `5` and `5000` pair (REQ-009, AC-1 evidence).
3. Leave `:55-57` (`db_config=MIN_DB_CONFIG`) and `:62-64` (`pytest.raises(ValueError, match="rag_db_path is not configured")` around `RagDatabaseConnection()`) byte-identical (REQ-009).
4. Add `test_missing_connection_knobs_named_together` (new): supply `rag_db_path` only and assert one `ValueError` message names `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` (REQ-009, AC-6).
5. Add `test_empty_vec_path_rejected` (new): supply all four values with `sqlite_vec_so=""` and assert the raise names `sqlite_vec_so` (REQ-009, AC-6).
6. Add `test_no_rag_side_knob_defaults` (new): assert `inspect.signature(RagDatabaseConnection.__init__).parameters[name].default is None` for each of the three knob names, adding `import inspect` to the import block (REQ-009, AC-1).
7. Run `uv run pytest tests/rag/test_db_connection.py -q` and confirm the collected count moves 18 to 21 with zero deletions (Plan Phase 4).

### Method
- Site-by-site keyword addition in the module's existing `patch("rag.db_connection.SQLiteHelper")` shape, plus one introspection case that does not patch anything.

### Details
- `MIN_DB_CONFIG` comes from `tests/agent/_config_test_defaults.py:19` and is already a valid `DbConfig`, so the `db_config` route case needs no edit even though that shared fixture keeps its own values (row Related Tests).
- The sites at `:136` and `:162` construct a connection object outside a patched `SQLiteHelper` and enter it through `patch.object` or a side-effected mock; they must gain the four values too, because after seq 05 `__enter__` raises on a path without knobs (REQ-009).
- Keep the `# type: ignore[assignment]` comments already present at `:188`, `:205`, `:223`, `:255`, `:277` untouched: mypy runs over `scripts` only, and those markers are the module's existing tracking-function shape.

## Compatibility considerations
- The module is the only test surface of `RagDatabaseConnection`'s constructor; the other 17 construction sites under `tests/rag/` outside this module build connections through fixtures that already supply the values, and `scripts/rag/pipeline.py:219-223` is the only production site (REQ-009, Affected areas).
- The rewritten expectations are coupled to seq 05's signature: landing this row before seq 05 raises at the 17 sites, and landing seq 05 alone breaks 17 cases, so they share one commit (Plan Implementation Intent).
- No case is deleted: the collected count rises 18 to 21, which is the mutation-detection evidence AC-9 records for this module (REQ-009).

## Security considerations
- The new cases prove that a supplied path cannot open a connection with unstated knobs or with an empty extension path, which is the fail-fast behavior AC-6 requires on the query path (AC-6).

## Rollback considerations
- Revert with seq 05 in the same commit: `test_no_rag_side_knob_defaults` (new) fails against the old literal defaults, and the 17 explicit sites are inert but harmless against them, which makes the coupling visible rather than silent (Plan Reversibility).

## Validation plan
- `uv run pytest tests/rag/test_db_connection.py -q` collects 21 and is green, with `:55-57` and `:63` behavior unchanged (REQ-009, Validation plan).
- `test_missing_connection_knobs_named_together` (new) reports one message naming all three knobs, and `test_empty_vec_path_rejected` (new) names `sqlite_vec_so` (AC-6).
- `test_no_rag_side_knob_defaults` (new) passes only after seq 05 deletes the three literals, and `rg -n "^\s+sqlite_timeout: int = |^\s+sqlite_busy_timeout_ms: int = " scripts/rag` returns no match (AC-1).
- `uv run pytest tests/rag -q` green and `uv run mypy scripts` green (AC-8).

## Completion criteria
- All 17 omitting sites supply the four values, `:31-36` no longer pins the rag-side literals, `:55-57` and `:62-64` are byte-identical, the three named cases exist and pass, and the module collects 21 green cases with no deletion (REQ-009; AC-1, AC-6).

## Out of Scope
- The source-side signature and guard (seq 05); the resolver default edits (seq 04); `tests/agent/_config_test_defaults.py`'s `MIN_DB_CONFIG`, which stays as the typed-config fixture (Plan Scope Out-of-Scope); the vec literal the rewritten expectations replace with test-owned values; the `RagDatabaseConnection(` sites in the other rag test modules, which are reached through fixtures that already supply the knobs; the eight `SimpleNamespace` embedding pairs (REQ-013, Plan Assumptions).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the collected count (18) and the `inspect.signature` default probe before any edit | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-009 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |
| 2 | Add the four values to the 17 omitting sites and rewrite the `:31-36` expectation in the Commit 3 commit with seq 05 | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-1 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |
| 3 | Add the three named cases and the `import inspect` line | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-6 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |
| 4 | Run the module suite (18 to 21 collected) plus the rag regression set and mypy | Completed | 2026-12-16 | 2026-12-16 | AC-6, AC-8 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-009
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/rag/test_db_connection.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 1237e6660: the module collects 18, holds 20 sites (18 omitting: `:29`, `:46`, `:63` (no-argument, stays byte-identical), `:90`, `:103`, `:106`, `:118`, `:130`, `:136`, `:152`, `:153`, `:162`, `:189`, `:207`, `:226`, `:239`, `:258`, `:282`; 1 typed-config `:55`; 1 explicit four-value `:71-76`), and `:31-36` pins the three literals exactly as recorded.
- The `:136` site is the only rewritten site whose `__enter__` reaches a real `SQLiteHelper` (it patches `_db` only), so its `sqlite_vec_so` must be the path that exists on the runner while the timeout pair stays test-owned; the 16 other rewritten sites run under a patched `SQLiteHelper` and can use the mock-shaped values.

## Execution Result (2026-12-16)
- Landed in the Commit 3 commit: 16 mock-patched sites expanded via `/tmp/opencode/piprev009_rewrite_db_connection_tests.py` (count-asserted 16 + 1 real-helper site = the 17 rewrites), the `:31-36` expectation re-pinned to the supplied `/custom/vec0.so`/10/10000 pair, `import inspect`, and the three new cases; collected 18 to 21 green with zero deletions, `tests/rag` green at 1079, mypy green over 512 files.
