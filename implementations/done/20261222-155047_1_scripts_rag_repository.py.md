## Goal
Make `RagRepository.vector_search` run on the real sqlite-vec `vec0` extension again: the current JOIN plus outer `LIMIT` query is rejected by vec0, so every vector leg fails (REQ-001: accepted query shape; REQ-002: bound `k` at the vec0 maximum; REQ-003: regression tests that would have caught it).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `scripts/rag/repository.py` (query text, one module constant, the bound parameters of `vector_search`) and its two companion test files. Not in scope: the FTS query, the `vector_search` signature and return type, the search stage, the schema.

## Assumptions
- Verified in Plan Step 2 against the real `/opt/llm/sqlite-vec/vec0.so` (v0.1.10-alpha.4): a JOIN with an outer `LIMIT` over `chunks_vec` is rejected; a subquery with `WHERE embedding MATCH ? AND k = ?` is accepted; `k` above 4096 fails.
- The `k` bound is applied by vec0 before the JOINs, so a `chunks_vec` row without a matching `chunks` row (an orphan) shortens the result below `top_k`. The Plan accepts that shortfall (it is not an error).
- Overlap judgment (Plan Step 8b): the only other Frozen Plan sharing a target with this Plan is the MQE-context Plan, on `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`; it edits a different bullet, so the two are compatible. This document does not touch that file.
- Evidence freshness: `tests/integration/conftest.py` changed after the evidence revision (a 3-line refactor); the cited behavior is unchanged and the Plan's line citation was corrected to `:141`.
- The integration test needs the extension file at `/opt/llm/sqlite-vec/vec0.so`; it is present on this host and absent in CI, so the test skips itself there.

## Design decisions
- Keep the KNN scan in a subquery that selects only `chunk_id` and `distance` with `embedding MATCH ? AND k = ?`; the outer query joins `chunks` and `documents`, orders by distance, and applies the requested `LIMIT`. This is the shape `scripts/agent/memory/retriever.py` already uses on the same extension, and it also stops the planner from moving the JOIN ahead of the vec0 scan.
- `k` is `min(top_k, maximum)` where the maximum is one named module constant, `_VEC0_MAX_K` (new), set to 4096. The outer `LIMIT` stays the caller's `top_k`, so a `top_k` above the maximum returns at most 4096 rows instead of raising.

## Alternatives considered
- Drop the outer JOINs and fetch content in a second query: rejected, it adds a round trip and a second fetch path for no gain.
- Let `top_k` above 4096 raise: rejected, `top_k` is configuration-driven and a clamp keeps the leg alive.
- Raise `k` to compensate for orphan rows: rejected, orphans are a data-integrity matter (the delete trigger removes them) and the shortfall is bounded and non-fatal.

## Implementation
### Target file
`scripts/rag/repository.py`

### Procedure
1. Add the module constant `_VEC0_MAX_K` (new) next to the other module-level definitions of `scripts/rag/repository.py`, with a one-line comment giving the source of the limit (the vec0 maximum for `k`).
2. Replace the `RagRepository._SQL_VEC` text with the subquery shape.
3. In `RagRepository.vector_search`, bind `(floats_to_blob(embedding), min(top_k, _VEC0_MAX_K), top_k)` instead of `(blob, top_k)`.
4. Leave `_validate_top_k`, the row mapping, and the log line unchanged.

### Method
- New query text (column list and aliases of the result are unchanged so the row mapping needs no edit):

  ```sql
  SELECT c.chunk_id, c.content, d.url, d.title, v.distance
  FROM (
      SELECT chunk_id, distance
      FROM   chunks_vec
      WHERE  embedding MATCH ? AND k = ?
  ) v
  JOIN   chunks     c ON c.chunk_id = v.chunk_id
  JOIN   documents  d ON d.doc_id   = c.doc_id
  ORDER  BY v.distance
  LIMIT  ?
  ```

- Placeholder order is blob, `k`, limit; the tuple passed to `_execute_with_timing` must match it.

### Details
- `distance` stays the first-class L2 distance column of vec0; callers read `r["distance"]` unchanged.
- The validation of `top_k` runs before the bound is computed, so the existing `ValueError` cases (0, negative, bool, string) are unaffected.

### Companion test files
- `tests/rag/test_rag_repository.py`
  - Procedure: in `TestRagRepository`, add a mock-based test that `vector_search` with `top_k=5` binds `(blob, 5, 5)` and with `top_k=5000` binds `(blob, 4096, 5000)`, reading the bound parameters from `mock_db.fetchall.call_args`; add an assertion that the executed text contains the subquery condition `embedding MATCH ? AND k = ?`. Keep `test_vector_search_delegates_to_db` and the invalid-`top_k` cases as they are.
  - Validation: `uv run pytest tests/rag/test_rag_repository.py -v` passes.
- `tests/integration/test_rag_repository_vec0.py` (new)
  - Procedure: create the module with a module-level skip when `/opt/llm/sqlite-vec/vec0.so` does not exist (its own `pytest.mark.skipif`, not the fallback of `apply_session_schema`). A fixture builds `rag.sqlite` in `tmp_path` with `build_rag_schema_sql(4)` through a `SQLiteHelper(db_path=..., sqlite_vec_so=...)` opened with `write_mode=True` and `row_factory=True`, inserts one `documents` row and three `chunks` rows with 4-dimension embeddings of known L2 distances into `chunks_vec` via `floats_to_blob`, plus one orphan `chunks_vec` row with no `chunks` row. Tests: (1) `vector_search` returns the three chunks ordered by distance with the nearest first (fails on the pre-fix shape with the vec0 JOIN error); (2) `top_k=2` returns exactly the two nearest; (3) the orphan row shortens the result without raising when `top_k` covers every vec row, asserting the orphan chunk id is absent and the three real chunks are present or fewer only by the orphan's displacement; (4) `top_k=5000` does not raise and returns the three chunks.
  - Validation: `uv run pytest tests/integration/test_rag_repository_vec0.py -v` passes here; temporarily restore the old `_SQL_VEC` and `(blob, top_k)` binding once, confirm tests (1), (2) and (4) fail, then restore the fix; with the extension absent the module reports skipped.

## Compatibility considerations
- Public interface unchanged: `vector_search(embedding, top_k)` keeps its signature, return type and `ValueError` behavior; its one production caller, `scripts/rag/stages/search.py`, needs no edit.
- Behavior change by design: a `top_k` above 4096 now returns at most 4096 rows instead of failing, and orphan `chunks_vec` rows can shorten a result below `top_k`.
- No schema or persisted-data change.

## Security considerations
N/A: the query stays fully parameterized; no value is interpolated into the SQL text.

## Rollback considerations
N/A: revert the commit; no data or schema is touched.

## Validation plan
- `uv run pytest tests/rag/test_rag_repository.py tests/integration/test_rag_repository_vec0.py -v`.
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` (all tests passing at HEAD before this change; the count is recorded in the Plan Background).
- `uv run ruff format --check` and `uv run ruff check` on the three changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept at baseline).
- `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 for the changed lines of `scripts/rag/repository.py`.
- Post-deploy operator check (not done here): one real `rag_run_pipeline` call returns vector hits.

## Completion criteria
- `_SQL_VEC` uses the vec0 subquery shape and `vector_search` binds `(blob, min(top_k, 4096), top_k)`.
- The new unit test and the new integration test pass here, the integration test fails on the pre-fix shape (verified once), and it skips when the extension file is absent.
- No other test in `tests/rag` or `tests/mcp_servers/rag_pipeline` regresses.
- Lint, types, import contracts, gates and diff-cover are clean for the changed files.

## Out of Scope
- The documentation sentence (the next procedure covers `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`).
- Orphan-row cleanup or a count of orphan rows in production (an open Unknown of the Plan).
- Deployment: handed off to `skills/deploy/SKILL.md` after commit and push, as the user decides.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_VEC0_MAX_K` (new), replace `_SQL_VEC`, and bind `(blob, k, top_k)` in `vector_search` | Completed | 20261222-155252 | 20261222-155351 | Files: scripts/rag/repository.py, tests/rag/test_rag_repository.py, tests/integration/test_rag_repository_vec0.py |
| 2 | Add the mock-based unit test and create the real-extension integration test; verify once that it fails on the pre-fix shape | Completed | 20261222-160555 | 20261222-160555 | Targeted: tests/rag/test_rag_repository.py + tests/integration/test_rag_repository_vec0.py 69 passed; new tests fail on old SQL (OperationalError) and pass on the fix |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-155351 | 20261222-160555 | ruff, mypy, lint-imports, bandit, fast gates pass; full suite 20275 passed, 2 failed (tests/agent/test_http_lifecycle_health_check.py, tests/tools/test_check_metadata_field_policy.py): both pass alone, unrelated to this change, cause unconfirmed; diff-cover Pass |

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
- **Requirement ID**: `REQ-001` (accepted query shape), `REQ-002` (`k` bound), `REQ-003` (regression tests)
- **Source issue**: `issues/20261221-215452_ragvec002_vec0-knn-join-limit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-152543_ragvec002_vec0-knn-join-limit.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-155047
- **Related target files**: `scripts/rag/repository.py`, `tests/rag/test_rag_repository.py`, `tests/integration/test_rag_repository_vec0.py`
