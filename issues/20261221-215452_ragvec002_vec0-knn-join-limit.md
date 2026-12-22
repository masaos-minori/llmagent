# RagRepository KNN query fails against the production vec0 extension: the JOIN with an outer LIMIT violates the vec0 knn constraint check

## Priority
High

## Summary
`RagRepository.vector_search` (`scripts/rag/repository.py`) builds its KNN query as a `chunks_vec` JOIN with a `LIMIT` clause placed after `ORDER BY` outside the vec0 table. Against the production sqlite-vec extension (`/opt/llm/sqlite-vec/vec0`, `vec_version()` `v0.1.10-alpha.4`) that query shape is rejected with `sqlite3.OperationalError: A LIMIT or 'k = ?' constraint is required on vec0 knn queries`, so every production vector-retrieval leg degrades and the RAG pipeline returns BM25-only results. Re-shape the query so vec0 accepts it while keeping the JOIN and the `vector_search` public contract, and pin the shape with a real-extension regression test.

## Background
Discovered during the post-deploy production verification of the ragsud001 batch (`plans/done/20261221-083034_ragsud001_sudachi-path-type-error.md`, REQ-008 hand-off; procedure `implementations/done/20261221-202325_01_scripts_shared_runtime_paths.py.md`) on 2026-12-21 at HEAD `8f5dad4e0`. The verification probe completed the pipeline (no sudachi TypeError), but its diagnostics reported `search degraded: 4 vector errors, 0 FTS errors` (`Operationally observed`, `/opt/llm/logs/search.log` lines 3329-3333). Line 3329 is the first occurrence of this constraint error in the log, i.e. the failure surfaced only when the previously blocking sudachi TypeError stopped aborting the pipeline before the SQL ran (`Strongly implied by code`, confidence Medium).
- `Explicit in code`: `_SQL_VEC` in `scripts/rag/repository.py` joins `chunks_vec cv` to `chunks`/`documents`, puts `cv.embedding MATCH ?` in the WHERE, and ends with `ORDER BY cv.distance LIMIT ?`.
- `Verified by execution` (2026-12-21 probe against `/opt/llm/sqlite-vec/vec0` with the canonical DDL from `scripts/db/schema_sql.py`): a plain `WHERE embedding MATCH ? ORDER BY distance LIMIT ?` query (no JOIN) succeeds; the same JOIN-plus-outer-LIMIT shape as `_SQL_VEC` fails with the constraint error; the JOIN shape with `AND k = ?` in the WHERE against `cv.embedding` succeeds.
- `Verified by execution`: the failure arrives as `sqlite3.OperationalError`, which is in `SearchStage`'s leg-catch tuple, so the pipeline degrades silently instead of aborting (consistent with the logged warnings; see `issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md` for the leg-catch policy).
- `Strongly implied by code` (replaces the original `store_impl.py` statement, which named a file that does not exist): the plain non-JOIN KNN form is already used by `scripts/agent/memory/retriever.py` and accepted by the production extension per the probe.
- `Verified by execution`: no committed test exercises this SQL against a real vec0 extension. `tests/rag/test_rag_repository.py` mocks `SQLiteHelper`; `tests/integration/` contains no `RagRepository` usage and no `MATCH` query execution, although `tests/integration/conftest.py` already loads `/opt/llm/sqlite-vec/vec0.so` when present (the fixture pattern the `plans/done/20261115-033931_dbreview001_logical-verify-vec-extension.md` batch established).

Adversarial verification (2026-12-22, re-run against the real extension on the development host, `vec_version()` `v0.1.10-alpha.4`, `/opt/llm/sqlite-vec/vec0.so` present, canonical schema from `db.schema_sql.build_rag_schema_sql`, 6 chunks plus one orphan `chunks_vec` row):

- `Verified by execution` (confirmed): the current shape (JOIN plus outer `LIMIT`) raises `OperationalError: A LIMIT or 'k = ?' constraint is required on vec0 knn queries.`; JOIN plus `k = ?` (unqualified or `cv.k`), JOIN plus `k = ?` plus an outer `LIMIT`, and a subquery `SELECT ... FROM chunks_vec WHERE embedding MATCH ? AND k = ?` joined afterward all succeed. The failure is reproducible without `/opt/llm` runtime data.
- `Verified by execution` (new, refutes an Unresolved Question): the `k = ?` forms do not preserve `top_k` when a `chunks_vec` row has no `chunks` row. With an orphan nearest to the query and `k = 3`, vec0 returns the orphan plus two real chunks, the JOIN drops the orphan, and only 2 rows come back. The bound applies before the JOIN. Orphans are a known condition (the `rag-prune-vec` command and `RagMaintenanceService` exist to remove them); the `chunks_vec_ad` trigger removes vec rows on chunk delete, so orphans arise from interrupted writes.
- `Verified by execution` (new): vec0 rejects `k` above 4096 (`k value in knn query too large, provided 4097 and the limit is 4096`). `RagRepository._validate_top_k` accepts any positive integer and `top_k_search` has no configured upper bound, so a configured `top_k` above 4096 would still make the leg fail after the shape fix.
- `Explicit in code` (new, in-repo precedent): `scripts/agent/memory/retriever.py` already solves the same constraint with a subquery over the vec0 table (`WHERE embedding MATCH ? AND k = ?`) joined to the base table afterward, and its docstring states that filters after the bound can return fewer than `limit` rows. The repository should reuse that shape rather than invent one.
- `Explicit in code` (correction): `scripts/db/store_impl.py` does not exist, so the issue's statement about `store_impl.py::vec_search` cannot be verified and is withdrawn; the plain non-JOIN accepted form is evidenced by the memory retriever and the probe above.
- `Explicit in code` (correction): the extension file is `/opt/llm/sqlite-vec/vec0.so` (the issue wrote `vec0`, the load name without the suffix). `tests/integration/conftest.py` provides `apply_session_schema`, which loads the extension for the session schema and, when the file is absent, falls back to creating the schema without the vec table; it does not skip a test and does not build the rag schema. The new test must build the rag schema itself (`build_rag_schema_sql`) and carry its own skip when the extension file is absent.
- `Explicit in code` (confirmed): `tests/rag/test_rag_repository.py::test_vector_search_delegates_to_db` asserts only `fetchall.assert_called_once()`, so a parameter-order change in the new query does not break it.
- `Documentation only` (checked): no document under `docs/` states the vec0 knn query-shape constraint; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` line 42 says only that KNN uses `RagRepository.vector_search` via `sqlite-vec`.

## Problem
In production, every vector leg of `rag_run_pipeline` fails at the SQL-shape constraint check, so semantic (KNN) retrieval contributes zero hits on every query and the pipeline silently returns degraded BM25-only results. The failure is invisible to the current test suite because the SQL is only ever run against mocks.

## Reason for Change
Production RAG quality is currently degraded on every query that has an embedding: the vector leg never returns rows. The degradation is silent (logged warning only), so it is not caught by startup or health checks. The ragsud001 fix just made this path reachable in production, and the constraint error is the first blocker on it; leaving it unfixed keeps the semantic-search half of the pipeline non-functional.

## Implementation Intent
Re-shape only the KNN query used by `RagRepository.vector_search` so the production vec0 extension recognizes its KNN limit when the vec0 table is JOINed - the `Verified by execution` evidence shows the `k = ?` form in the vec0 table's WHERE clause is accepted while the outer `LIMIT` is not. Keep the responsibility boundary unchanged: `RagRepository` still owns the query shape, `SearchStage` and the leg-catch/degradation policy stay as they are, and the public contract of `vector_search` (embedding list in, ordered `RagHit` list out, `top_k` validation) does not change. Add the missing regression layer: a test that runs the repository's vector query against the real extension through the existing integration fixture, so a future SQL reshaping that breaks the constraint check fails a test instead of production.

## Target Files or Areas
- `scripts/rag/repository.py` (the `_SQL_VEC` query shape and its `k` bound)
- `scripts/agent/memory/retriever.py` (read only: the precedent for the shape)
- `scripts/db/schema_sql.py` (read only: `build_rag_schema_sql` for the test)
- `tests/integration/` (new real-vec0 regression test; exact file name `Unknown`)
- `tests/rag/test_rag_repository.py` (contract-preservation reference; expected to stay green)
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` and/or `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (record the vec0 knn query-shape constraint as a domain constraint; exact placement `Needs confirmation`)

## Required Changes
- Change the `_SQL_VEC` KNN form to the subquery shape (the vec0 scan with `MATCH ? AND k = ?` inside a subquery, joined to `chunks` and `documents` afterward, ordered by distance, limited to `top_k`), matching the memory retriever precedent. Bound `k` by the vec0 maximum (4096) while the outer limit stays `top_k`, so a larger configured `top_k` degrades to 4096 candidates instead of failing the leg.
- Keep the JOINs to `chunks`/`documents` and the distance-ascending order with `top_k` limiting; do not change `vector_search`'s signature, validation errors, or `RagHit` fields.
- Add one integration regression test that loads the real extension (the extension-loading pattern of `tests/integration/conftest.py`), builds the rag schema with `build_rag_schema_sql`, inserts known embeddings, and asserts `RagRepository.vector_search` returns rows in distance order bounded by `top_k`; the test carries its own skip when the extension file is absent. It also pins the orphan behavior (an orphan `chunks_vec` row inside the bound yields fewer than `top_k` rows and no error) and the `top_k` above 4096 behavior.
- Record the vec0 knn query-shape constraint (JOIN requires the KNN bound vec0 can see) in the RAG search-stage or DB schema documentation as a constraint, not as a duplicated SQL listing.

## Constraints
- The fix MUST pass against the pinned production extension `/opt/llm/sqlite-vec/vec0` (`v0.1.10-alpha.4`); the dev environment loads the same `.so` in integration tests.
- Preserve `RagRepository.vector_search`'s public contract and its current exception behavior (`ValueError` on invalid `top_k`).
- Do not change `SearchStage`'s leg-catch tuples or the degraded-diagnostics semantics (owned by the piprev012 taxonomy decision).
- Do not change the `chunks_vec` schema, the extension build (`deploy/build_sqlite_vec.sh`), or embedding dimensions.
- Rolling the fix out requires the normal binary rebuild + deploy flow (`mcp_rag_pipeline` binary), outside the code change itself.

## Acceptance Criteria
- A probe or integration test runs the repository's vector KNN query against the production extension with the canonical schema and returns rows with no constraint error.
- The new regression test fails against the pre-fix SQL shape and passes against the fixed shape (verified by temporarily reverting the SQL locally).
- `tests/rag/test_rag_repository.py` and the filtered full suite pass unchanged; lint and type gates pass.
- Post-deploy production probe of `rag_run_pipeline` reports zero vector-leg errors in the search diagnostics (`0 vector errors`, or non-empty vector hits in `SearchDiagnostics`).
- The documentation records the vec0 knn query-shape constraint and matches the code.

## Testing Expectations
- New integration test under `tests/integration/` using the real `vec0` extension fixture (skips without the extension file), covering: row-return, distance-ascending order, and `top_k` bound.
- Existing unit tests (`tests/rag/test_rag_repository.py`) must stay green to prove the public contract is unchanged.
- Manual production verification after deploy: re-run the rag pipeline probe and confirm the `search degraded: N vector errors` warning no longer appears for embedded queries.
- Full filtered suite plus the standard lint/type/security gates.

## Documentation Impact
Documentation must be updated. Record the sqlite-vec constraint that a JOINed vec0 knn query needs a limit form vec0 can evaluate (`k = ?` in the vec0 table's WHERE when JOINed; a bare outer `LIMIT` is rejected) as a domain constraint near the existing `chunks_vec` schema reference or the search-stage leg description. State intent and failure behavior only; do not duplicate the SQL statement text (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Out of Scope
- `SearchStage` catch-policy taxonomy and the degraded-diagnostics semantics (piprev012 domain).
- `scripts/agent/memory/retriever.py` and the memory vector query (the precedent is read only; its behavior and tests are not changed).
- sqlite-vec extension version upgrades, `chunks_vec` schema changes, embedding-dimension changes.
- The rag MCP server's tool metadata, auth, and health behavior.
- Whether production vector search succeeded before 2026-12-21 (investigation is not required to fix the SQL).

## Dependencies
- `issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md` (blocks nothing; documents the leg-catch behavior that hides this failure - re-verify after this fix that degradation only reflects genuine leg failures).
- `plans/done/20261115-033931_dbreview001_logical-verify-vec-extension.md` (no dependency; its `tests/integration/conftest.py` extension-loading fixture is the pattern the new test MUST reuse).

## Unresolved Questions
- Whether production vector search ever returned rows before 2026-12-21: `logs/search.log` records no success evidence and the first constraint error is the 2026-12-21 probe line. `不明` / `Needs confirmation` (not blocking the fix).
- Whether the vec0 extension version changed recently enough to introduce the JOIN-plus-LIMIT rejection: no version-upgrade record found. `不明` / `Needs confirmation`.
- Whether the `k = ?` form preserves `top_k` semantics for the JOINs: refuted for orphan `chunks_vec` rows (see Background). Decision taken on 2026-12-22 on the recommendation: accept the shortfall, as the memory retriever does, and record it as a documented property instead of adding a doubling loop, because the JOINs add no filter and orphans are removable with `rag-prune-vec`. A doubling loop stays a possible later issue if production shows orphans (`Needs confirmation`).
- Which document (`rag_03_04` search stages vs `db_02` schema reference) is the right home for the constraint paragraph. `Needs confirmation` during planning.

## AI Implementation Instruction
Change only the KNN query shape in `scripts/rag/repository.py` plus the new integration test; do not restructure `RagRepository`, the stages, or the leg-catch policy. Re-verify the candidate SQL against `/opt/llm/sqlite-vec/vec0` before committing, and stop and report if the real-extension fixture pattern conflicts with the repository test policy. Keep the docs addition to one constraint paragraph; do not paste SQL into docs. Do not touch `scripts/db/store_impl.py`, the schema DDL, or the extension build scripts. Do not deploy or rebuild binaries as part of this issue unless explicitly asked.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan (discovered during the deploy verification of `plans/done/20261221-083034_ragsud001_sudachi-path-type-error.md`)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-215452
- **Related target files**: `scripts/rag/repository.py`; `tests/integration/` (new test file, name `Unknown`); `tests/rag/test_rag_repository.py`; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` / `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
