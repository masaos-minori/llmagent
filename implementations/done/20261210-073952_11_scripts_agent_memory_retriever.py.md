## Goal

Make retrieval fall back by cause, skip KNN when the vector schema mode is off, widen the KNN candidate bound until the in-scope hits are enough or the vector table is exhausted, and drop the unused `memory_type` argument (`REQ-001`, `REQ-003`, `REQ-005`; `AC-001`, `AC-003`, `AC-005`).

## Scope
**Release unit**: N/A: not part of a release unit

`VectorRetriever.knn_search` (signature and bound loop), `HybridRetriever.search` (cause-aware fallback and mode skip), the `HybridRetriever.knn_search` wrapper, and one new module-level classification helper.

## Assumptions

- Verified 20261210: the broad catch is `except sqlite3.OperationalError as e` at `scripts/agent/memory/retriever.py:286`, so a malformed statement, an integrity error surfaced as `OperationalError` and a missing vec table all take the same FTS-only path today.
- Verified the post-bound filtering: `params.insert(1, limit)` (line 191) binds `k = ?` inside the `episodic_events_vec` subquery (line 198) while `repo_filter`, `branch_filter` and `exclusion` apply after the `JOIN` (lines 201-204), and the comment at lines 188-190 already states the filters "can return fewer than `limit` rows".
- `memory_type` is unused in the body: it is never referenced after line 174, and the canonical event table has no such column (the comment at lines 182-184 and 276-277 say so). Its call sites were `scripts/agent/memory/retriever.py:280` (positional `None`), `scripts/agent/memory/retriever.py:312` (wrapper pass-through), `scripts/agent/memory/ingestion.py:193` (`memory_type=None`), and `tests/agent/memory/test_memory_retriever.py:593` (all pre-edit positions; the post-edit test call is `tests/agent/memory/test_memory_retriever.py:598`).
- The module's own KNN query path packs through `_floats_to_blob(embedding)` with no dimension (line 186), so once Plan row 8 enforces `db/store_protocols.py:get_embedding_dims()` the fixture dimension in `tests/agent/memory/test_memory_retriever.py` (`_EMBED_DIM = 384`, line 43, used by `build_session_schema_sql(_EMBED_DIM)` at lines 223 and 233) has to be the configured value; the companion procedure below carries that change.
- `DbConfig.session_vector_enabled` is the typed mode flag (`scripts/db/config.py:48`) and the retriever already holds `self._db_config` (line 169, 241), so the mode check needs no new constructor argument.
- The module is 11141 B, under the 32768 B file gate the Plan cites, and this row adds a short helper and a loop.

## Design decisions

- Cause-aware fallback: a new module-level `_missing_vector_capability(exc: sqlite3.OperationalError) -> bool` matches only the two shapes of a capability that is absent by design (`no such table: episodic_events_vec` and `no such module: vec0`); those keep the FTS-only degradation with `last_retrieval_mode = "fts_only"`, and every other `sqlite3.OperationalError` is re-raised instead of swallowed (`REQ-003`).
- Mode skip before the query: when `self._db_config.session_vector_enabled` is false, `HybridRetriever.search` returns the FTS hits without touching the vec table. This is the designed-degradation branch, so it records `last_retrieval_mode = "fts_only"` and increments `fts_fallback_count` the same way the other FTS-only paths do (lines 269-273, 292-296), rather than introducing a third observable.
- Widened bound as a doubling loop inside `knn_search`: start at `max(limit, self._fts.candidate_limit)`, and while the in-scope rows are fewer than `limit` and the bound is below the vector row count, double the bound and re-run. The vector row count is read once per call with `SELECT COUNT(*) FROM episodic_events_vec`, so the loop stops at exhaustion. `vec0` offers no offset, so re-running with a larger `k` is the only way to widen the same scan, and the iteration count is bounded by `log2(row_count / candidate_limit)`.
- Drop `memory_type` from `VectorRetriever.knn_search` and the `HybridRetriever.knn_search` wrapper: `REQ-001` removes it, and the values passed today (`None` at both call sites) show no caller distinguishes a type.

## Alternatives considered

- Always query with `k = row_count`: rejected, it removes the bound that keeps the vec0 scan cheap on a large `episodic_events_vec` for the common case where the first candidate window already fills `limit`.
- Filter inside the vec0 subquery: rejected for this Plan, `vec0` requires the `k = ?` bound on the scan itself and the repository and branch columns live on `episodic_events`, so the filtering stays a join and the bound is what widens (the Plan's `REQ-005` wording).
- Keep `memory_type` and validate it: rejected, the canonical event table has no type column, so the argument can never resolve to a filter.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`

### Procedure
- Add the module-level helper `_missing_vector_capability` (new) after `_build_query_params` (after line 74), matching `"no such table: episodic_events_vec"` and `"no such module: vec0"` in `str(exc)`.
- `VectorRetriever.knn_search` (lines 171-222): remove the `memory_type: str | None` parameter (line 174) and rewrite the docstring (lines 180-186) to state the degraded-mode contract (raises `sqlite3.OperationalError` when the vec table or the vec0 module is missing) and drop the `memory_type` sentence (lines 182-184).
- In `VectorRetriever.knn_search`, build the parameters once with the bound instead of `limit`: replace `params.insert(1, limit)` (line 191) with a `bound` variable, and run the query in the doubling loop described above. Keep the SQL text (lines 193-207) and the hit-building block (lines 209-222) shape, and read the vector row count once, inside the same `SQLiteHelper.open(...)` context, before the loop.
- `HybridRetriever.search` (lines 252-301): after the `embedding is None` branch (lines 269-273), add the mode-disabled branch (`not getattr(self._db_config, "session_vector_enabled", True)`) that logs `retrieval: fts_only (reason=vector_mode_disabled)`, sets `last_retrieval_mode`, increments `fts_fallback_count` and returns `fts_hits`. Replace the broad `except sqlite3.OperationalError` handler (lines 286-290) with: if `_missing_vector_capability(e)` (new) takes the existing FTS-only path (same logging, mode and counter), otherwise `raise`. Remove the `None` positional argument from the `self._vec.knn_search(...)` call (lines 278-285) and the stale comment at lines 276-277.
- `HybridRetriever.knn_search` (lines 303-312): remove the `memory_type` parameter (line 306) and pass the remaining arguments through to `self._vec.knn_search` (line 312).
- Keep `score` semantics wording only on the DTO (`scripts/agent/memory/models.py`, Plan row 6); this row cites `last_retrieval_mode` as the reader that tells which mode produced the scores.

### Method
- The two public entry points keep their keyword names (`limit`, `branch`, `repo`, `session_id`), so the only signature change is the removed `memory_type`.
- The `ORDER BY mv.distance` clause and the `-distance` score conversion (lines 205, 217-221) are unchanged.

### Details
- The loop re-runs the identical statement with a larger `k`; the trailing `LIMIT ?` stays the caller's `limit`, so widening the candidate bound never returns more hits than asked for.
- A `session_vector_enabled` value that a test double does not expose is read as `True` through `getattr`, matching the shape `scripts/agent/memory/write_ops.py:_vector_enabled` already uses.

### Companion test files
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: change `_EMBED_DIM = 384` to `_EMBED_DIM = get_embedding_dims()`, adding `from db.store_protocols import get_embedding_dims` to the import block, so the schema built at `tests/agent/memory/test_memory_retriever.py` line 223 and line 233 (pre-edit positions) and the `[0.1] * _EMBED_DIM` query vectors match the dimension `_floats_to_blob` now requires; update `retriever_without_vec.knn_search([0.1] * _EMBED_DIM, None, limit=5)` to `knn_search([0.1] * _EMBED_DIM, limit=5)` (line 593 pre-edit, line 598 after the companion edits); add a fallback-classification case that raises a non-capability `sqlite3.OperationalError` and asserts it propagates instead of returning FTS-only hits, while the existing missing-table case (line 597 through 608 pre-edit, line 592 through 613 after the companion edits) still degrades with `last_retrieval_mode == "fts_only"` and `fts_fallback_count == 1`; add a vector-disabled case on a `DbConfig` with `session_vector_enabled=False` asserting FTS-only hits, `last_retrieval_mode == "fts_only"`, and that no vec table read happens (fixture built from `build_session_schema_sql(..., vector_enabled=False)`); add a KNN-scoping case where the nearest rows in the in-memory vec table belong to another repository or branch and assert `limit` in-scope hits are still returned after widening; add a score-semantics case asserting `last_retrieval_mode` distinguishes `fts_only` and `hybrid` for the same query so the scores are compared only within one mode.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py` passes; the classification and scoping cases fail against the pre-change code (the broad catch swallows the error, and the fixed bound drops in-scope hits).
  - 3b correction (20261210): the plain vec0 stand-in cannot execute a real vec0 scan, so the fixture was adapted to the classification instead of patching `fetchall`: the stand-in carries `k` and `distance` columns and stays empty, so hybrid cases degrade through the empty-Vector path; the non-capability case uses a Vector table without those columns (`no such column` propagates); the vector-disabled case uses `build_session_schema_sql(..., vector_enabled=False)` with `session_vector_enabled=False`; the score-mode case mocks `retriever._vec.knn_search`. The KNN-scoping case was relocated to the Plan row 21 companion tests/agent/memory/test_memory_vec_session.py (`test_knn_widens_the_bound_to_fill_in_scope_hits`) because it needs the real vec0 scan.

## Compatibility considerations

- Public signature removal: `VectorRetriever.knn_search` and `HybridRetriever.knn_search` lose a positional argument. The in-repository call sites were `scripts/agent/memory/retriever.py:278-285` (positional `None`) and `scripts/agent/memory/retriever.py:312` (wrapper pass-through), the `memory_type=None` argument in the Plan row 12 target file scripts/agent/memory/ingestion.py, and the KNN calls in the Plan row 21 companion test module; all were updated in this Plan run.
- Behavior change for a broken query: a non-capability `OperationalError` now reaches the caller. The production callers of these entry points are `scripts/agent/memory/injection.py` (the retrieval path) and `scripts/agent/memory/ingestion.py` (the KNN wrapper), and neither wraps its call in an `OperationalError` handler, so an integrity failure surfaces as an exception rather than silently returning fewer hits.
- `tools/generate_reference_table.py --check` reports manifest drift once `knn_search`'s signature changes, until Plan rows 23 and 24 regenerate the manifest and the generated reference.

## Security considerations

- The SQL text keeps literal clauses with `?`-bound values only (the `# nosec B608` comment stays), and the count query is a literal statement; `bandit` keeps its current finding set.

## Rollback considerations

- N/A: revert the commit together with Plan rows 12, 20 and 21, which pin the removed argument and the new fallback classification; a partial revert leaves the test modules failing.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py tests/agent/memory/test_memory_vec_session.py tests/agent/memory/test_memory_layer.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.
- `wc -c scripts/agent/memory/retriever.py` stays under the 32768 B gate the Plan cites.

## Completion criteria

- A non-capability `OperationalError` propagates, the mode-disabled path never reads `episodic_events_vec`, the scoping test returns `limit` in-scope hits, `rg -n "memory_type" scripts/agent/memory/retriever.py` returns nothing, and the retriever tests pass.

## Out of Scope

- The score-semantics documentation on `EpisodicHit` (Plan row 6), the `memory_type=None` call site in `scripts/agent/memory/ingestion.py` (Plan row 12), and the exact-hash accessor switch (Plan row 12).
- Changing `scripts/agent/memory/scoring.py` or `scripts/agent/memory/rrf.py` score formulas.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-100619 | 20261210-101653 | four changes in one row: fallback cause, mode skip, widened bound, dropped argument Files: scripts/agent/memory/retriever.py, tests/agent/memory/test_memory_retriever.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-101653 | 20261210-101653 | companion test_memory_retriever.py: stand-in extended with k/distance columns, knn call fixed, non-capability-propagation, vector-mode-disabled and score-mode cases added; 3b correction recorded in this document (scoping case relocated to Plan row 21); 67 tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-101711 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-101711 | 20261210-101711 | N/A: generated reference rows are Plan rows 23, 24 |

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
- **Requirement ID**: `REQ-001` (remove the unused `memory_type` KNN argument), `REQ-003` (cause-aware fallback), `REQ-005` (widened KNN bound), `REQ-006` (score semantics readable through `last_retrieval_mode`), `REQ-007` (regression tests)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`
