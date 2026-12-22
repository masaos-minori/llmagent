## Goal
- Make `RagRepository.vector_search` return KNN rows against the production sqlite-vec extension by changing its query to a shape vec0 accepts, keep the public contract, and add the missing real-extension regression test and the documented constraint, so the vector leg of `rag_run_pipeline` stops degrading to BM25-only on every query.

## Priority
High

## Scope
- **In-Scope**: the KNN query shape and its `k` bound in `scripts/rag/repository.py`; a CI-runnable unit test of the bound; one real-extension integration test; one documentation statement of the vec0 constraint.
- **Out-of-Scope**: `SearchStage` catch tuples and the degraded-diagnostics semantics (leg-failure taxonomy domain); the memory vector query in `scripts/agent/memory/retriever.py` (read as the precedent, not changed); the `chunks_vec` schema, the extension build, embedding dimensions, and extension upgrades; the rag MCP server tool metadata, auth, and health behavior; whether production vector search ever succeeded before 2026-12-21; a candidate-doubling loop for orphan rows (a possible later issue).
- **Dependencies**: no ordering dependency on another Plan or Issue. The leg-failure taxonomy Issue (archived) documents the catch policy that hides this failure; re-verify after the fix that degradation reflects only genuine leg failures (a post-deploy check, not a step of this Plan). The extension-loading pattern of the dbreview001 plan (archived) is the pattern the new test reuses. `plans/` siblings that also edit `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (the MQE-context plan) edit a different section; named by title only.

## Background
Verified at current source and by execution (Step 2, 2026-12-22):
- `Explicit in code`: `RagRepository._SQL_VEC` (`scripts/rag/repository.py` `:119-127`) joins `chunks_vec cv` to `chunks` and `documents`, filters `cv.embedding MATCH ?`, and ends `ORDER BY cv.distance LIMIT ?`; `vector_search` (`:159-181`) passes `(floats_to_blob(embedding), top_k)` (checked in Step 2).
- `Verified by execution`: against `/opt/llm/sqlite-vec/vec0.so` (`vec_version()` `v0.1.10-alpha.4`) with the canonical schema from `db.schema_sql.build_rag_schema_sql`, the current shape raises `OperationalError: A LIMIT or 'k = ?' constraint is required on vec0 knn queries.`; JOIN plus `k = ?` (plain or `cv.k`), JOIN plus `k = ?` plus an outer `LIMIT`, and a vec0 subquery with `k = ?` joined afterward all succeed (checked in Step 2).
- `Verified by execution`: with an orphan `chunks_vec` row (no `chunks` row) nearest to the query and `k = 3`, the `k = ?` forms return 2 rows, because the bound applies before the JOIN; vec0 rejects `k` above 4096 (`k value in knn query too large, provided 4097 and the limit is 4096`) (checked in Step 2).
- `Explicit in code`: `scripts/agent/memory/retriever.py` `:195-230` already uses the subquery shape (`WHERE embedding MATCH ? AND k = ?` inside a subquery, joined to `episodic_events` afterward) and documents that filters after the bound can return fewer than `limit` rows (checked in Step 2).
- `Explicit in code`: `RagRepository._validate_top_k` (`scripts/rag/repository.py` `:143-147`) accepts any positive integer; `top_k_search` has only a minimum of 1 in `scripts/shared/config_validator.py` (checked in Step 2).
- `Explicit in code`: `tests/integration/conftest.py` `_VEC_SO` (`:137`) and `apply_session_schema` (`:141`) load the extension for the session schema and fall back to a schema without vec tables when the file is absent; no test builds the rag schema or runs `RagRepository` against a real extension; `tests/rag/test_rag_repository.py` `test_vector_search_delegates_to_db` (`:507-524`) mocks the helper and asserts only `fetchall.assert_called_once()` (checked in Step 2).
- Corrections to the Issue: it cited `scripts/db/store_impl.py`, which does not exist; it named the extension `vec0` (the file is `vec0.so`); it expected `k = ?` to preserve `top_k` for the JOINs (refuted for orphan rows). All three are reflected here rather than in the Issue's original claims.
- Coverage baseline at HEAD `76e4a9326` (targeted run, Step 5): `scripts/rag/repository.py` 98% (uncovered `:59-60`, `:109`, none in the changed region); `tests/rag` plus `tests/mcp_servers/rag_pipeline` 1493 passed before any change.
- Path B: 4 target rows (more than 3 files).

## Problem
In production every vector leg of `rag_run_pipeline` fails at the vec0 constraint check, so semantic retrieval contributes no hits and the pipeline silently returns BM25-only results; the SQL is exercised only against mocks, so no test catches it.

## Reason for Change
Production RAG quality is degraded on every query that has an embedding, and the degradation is a logged warning only, so no startup or health check reports it. The sudachi fix made this path reachable in production; the constraint error is the first blocker on it.

## Implementation Intent
- Reshape only the KNN query of `RagRepository.vector_search`: the vec0 scan moves into a subquery carrying `embedding MATCH ? AND k = ?`, which is joined to `chunks` and `documents` afterward, ordered by distance and limited to `top_k`. This is the shape the memory retriever already uses and the probe verified.
- Bound `k` by the vec0 maximum (4096) while the outer limit stays `top_k`, so a configured `top_k` above 4096 yields at most 4096 hits instead of failing the leg.
- Keep the responsibility boundary: `RagRepository` owns the query shape; `SearchStage`, its catch policy, and the `vector_search` signature, `ValueError` on invalid `top_k`, and `RagHit` fields do not change.
- Accept that a `chunks_vec` row without a `chunks` row inside the bound reduces the returned count below `top_k` (the memory retriever's documented behavior); orphans are removed by the existing `rag-prune-vec` command. Record this as a documented property and pin it in a test.
- Add the missing regression layer: one test that runs the repository against the real extension and one mock-based unit test of the bound that also runs where the extension is absent.

## Requirements
- `REQ-001`: `RagRepository.vector_search` returns rows, in ascending distance order and at most `top_k`, against the production vec0 extension with the canonical rag schema, with no constraint error.
- `REQ-002`: the public contract is unchanged (signature, `ValueError` for invalid `top_k`, `RagHit` fields), and a `top_k` above the vec0 maximum of 4096 is bounded to 4096 candidates instead of raising.
- `REQ-003`: a regression test runs `RagRepository.vector_search` against the real extension (skipped when the extension file is absent) and fails on the pre-fix query shape; a unit test pins the `k` bound where the extension is absent.
- `REQ-004`: the documentation records the vec0 knn query-shape constraint and the orphan-row property as a domain constraint, without the SQL text.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/repository.py` | Modify: replace `RagRepository._SQL_VEC` with the vec0-subquery shape, add a module constant for the vec0 `k` maximum, and pass `(blob, k, top_k)` from `vector_search` with `k = min(top_k, maximum)` | the current JOIN plus outer `LIMIT` is rejected by vec0, so every vector leg fails | REQ-001; REQ-002; AC-1; AC-2; AC-3 | `scripts/rag/repository.py` `_SQL_VEC` `:119-127` and `vector_search` `:159-181`; precedent `scripts/agent/memory/retriever.py` `:195-230`; probe 2026-12-22 (checked in Step 2) | `tests/rag/test_rag_repository.py`; `tests/integration/test_rag_repository_vec0.py` | Verified |
| `tests/rag/test_rag_repository.py` | Modify: add a mock-based unit test that `vector_search` passes `k` bounded to 4096 and the original `top_k` as the limit, and that invalid `top_k` still raises | pins the bound in CI, where the extension is absent | REQ-002; REQ-003; AC-3; AC-5 | `tests/rag/test_rag_repository.py` `TestRagRepository.test_vector_search_delegates_to_db` `:507-524` and the invalid-`top_k` cases `:975-981` (checked in Step 2) | itself | Verified |
| `tests/integration/test_rag_repository_vec0.py` | Create: new test building the rag schema with `build_rag_schema_sql`, loading `/opt/llm/sqlite-vec/vec0.so`, inserting known embeddings plus one orphan `chunks_vec` row, and asserting row presence, distance order, the `top_k` bound, the orphan shortfall without error, and a `top_k` above 4096; skips when the extension file is absent | the only real-extension coverage of the repository SQL; fails on the pre-fix shape | REQ-001; REQ-003; AC-1; AC-4 | `tests/integration/conftest.py` `_VEC_SO` `:137` and `apply_session_schema` `:141` (pattern to reuse, its fallback does not skip); `scripts/db/schema_sql.py` `build_rag_schema_sql` `:185` (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify: extend the `SearchStage` KNN bullet (`### 5.2 SearchStage`) with the vec0 constraint and the orphan-row property, stated as intent and failure behavior without SQL text | the constraint is recorded nowhere and a future reshaping would reintroduce the failure | REQ-004; AC-6 | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` KNN bullet `:42` states only that KNN uses `RagRepository.vector_search` via `sqlite-vec` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/retriever.py` | The in-repo precedent for the vec0 subquery shape and the documented fewer-than-limit property | `scripts/rag/repository.py`; REQ-001 |
| `scripts/db/schema_sql.py` | `build_rag_schema_sql` supplies the canonical `chunks_vec`, `chunks`, and `documents` DDL for the integration test | `tests/integration/test_rag_repository_vec0.py`; REQ-003 |
| `tests/integration/conftest.py` | The extension-loading pattern and `_VEC_SO` path to reuse; its absent-extension fallback is not a skip | `tests/integration/test_rag_repository_vec0.py`; REQ-003 |
| `scripts/rag/stages/search.py` | Confirms the leg-catch tuple that converts the vec0 error into degradation and is not changed | REQ-001 (Out-of-Scope boundary) |
| `scripts/shared/config_validator.py` | `top_k_search` has no upper bound, which is why `k` is clamped | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): the integration test, run against `/opt/llm/sqlite-vec/vec0.so`, returns the inserted chunks in ascending distance order with no `OperationalError`.
- AC-2 (REQ-001, REQ-002): the result never exceeds `top_k` rows, and `vector_search`'s signature, `ValueError` behavior, and `RagHit` fields are unchanged.
- AC-3 (REQ-002): `top_k` above 4096 does not raise; the query binds `k` at 4096 and the outer limit at the requested `top_k`.
- AC-4 (REQ-003): the integration test fails when the repository query is temporarily reverted to the pre-fix shape (verified locally once, not committed) and skips when the extension file is absent.
- AC-5 (REQ-003): the unit test fails if `k` is passed unbounded and passes with the bound, and runs without the extension.
- AC-6 (REQ-004): the documentation states the constraint (a vec0 scan needs its own `k` bound, a bare outer `LIMIT` over a JOIN is rejected, the bound applies before the JOINs so orphan `chunks_vec` rows can reduce the count) without SQL text, and matches the code.

## Tests
- Unit (`tests/rag/test_rag_repository.py`, REQ-002, REQ-003): assert the parameters `vector_search` hands to `fetchall` for `top_k` of 5 and of 5000, and the unchanged `ValueError` cases.
- Integration (`tests/integration/test_rag_repository_vec0.py`, REQ-001, REQ-003): real extension; row presence, distance order, `top_k` bound, orphan shortfall with no error, `top_k` above 4096.
- Existing suites stay green: `tests/rag/test_rag_repository.py` and `tests/rag/test_search_stage*.py` style tests (`tests/rag`).
- diff-cover: `scripts/rag/repository.py` changes, so the gate runs (`rules/toolchain.md` section 7); the changed lines execute in the existing mock test and the new unit test.

## Documentation Impact
Yes, small (REQ-004): the SearchStage KNN statement in `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` records the vec0 query-shape constraint and the orphan-row property as constraints, not as SQL (`skills/DESIGN.md` Avoid implementation-reference duplication). The target document comes from `docs/00_index.md`'s RAG pipeline row; `docs/41_db/db_02_architecture_and_schema-schema-reference.md` is not changed because the constraint belongs to the retrieval leg, not the schema.

## Assumptions
- The subquery shape accepted for `episodic_events_vec` is accepted for `chunks_vec`; supported by the probe on the rag schema (Step 2), not only by analogy.
- Accepting a count below `top_k` for orphan rows is consistent with the memory retriever's documented behavior; the JOINs add no filter, and `rag-prune-vec` removes orphans (decision taken on the Issue's recommendation, Step 2).
- The development host's `/opt/llm/sqlite-vec/vec0.so` is the same build as production (same `vec_version()` `v0.1.10-alpha.4`); the integration test therefore represents production.
- Overlap judgment (Step 8b): `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` is also a target of the MQE-context plan; that plan edits the `MqeStage` bullet in `### 5.1`, this Plan edits the KNN bullet in `### 5.2`, so the two are compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether production vector search ever returned rows before 2026-12-21 | `/opt/llm/logs/search.log` has no success record before the first constraint error | Not needed for the fix; inspect older logs only if the history matters | False |
| UNK-02 | Whether the extension version changed recently enough to introduce the rejection | No upgrade record found | Not needed for the fix; check `deploy/build_sqlite_vec.sh` history if needed | False |
| UNK-03 | Whether production `chunks_vec` holds orphan rows today, which would make results shorter than `top_k` | No count taken on the production database | Post-deploy: run the `rag-prune-vec` maintenance report (operator command) and compare the count; revisit a candidate-doubling loop only if the count is material | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/repository.py` | Modify | Medium: the only vector query of the RAG pipeline; one caller (`SearchStage`) | 5 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_repository.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_repository_vec0.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3): `rag.repository` is imported by `rag.stages.search` only on the vector path; `lint-imports` reports 10 contracts kept at HEAD; the change adds no import.
- Consumer scan: `vector_search` has one production caller, `scripts/rag/stages/search.py` (`repo.vector_search(embedding, top_k)`); no signature or return change, so no consumer needs a row. `_SQL_VEC` is a class attribute referenced only inside `repository.py` (`rg`, Step 3).
- Query shape: the vec0 scan subquery selects `chunk_id` and `distance` with `MATCH` and `k`; the outer query joins `chunks` and `documents`, orders by distance, and applies the requested limit. A subquery also protects against the planner moving the JOIN ahead of the vec0 scan.
- Bound: a module constant holds the vec0 maximum of 4096 (verified by probe); `vector_search` computes `k = min(top_k, maximum)`.
- Predictable fallout: module size `scripts/rag/repository.py` is 10994 B, far below the 32768 B gate (not affected); no `tools/` change, so no tool inventory row; the change is not in a generated-reference domain (`generate_reference_table.py --check` reports no drift for `scripts/rag` at HEAD, not affected); no pinned count in `tests/` depends on the query text.
- Persisted schema check: not applicable (no DDL change).
- Operational dependency inspection (Step 3): no process holds `/opt/llm/db/rag.sqlite` (`fuser`, no output); the rag pipeline MCP server is not listening on the development host, so no live probe of the server is possible here and the post-deploy check is an operator step.

## Implementation steps
1. **Phase 1: Query shape and k bound**
   - [ ] Replace `_SQL_VEC` with the subquery shape, add the vec0 `k` maximum constant, and bind `(blob, k, top_k)` with `k = min(top_k, maximum)` (REQ-001; REQ-002; `scripts/rag/repository.py`).
2. **Phase 2: Regression tests**
   - [ ] Add the mock-based unit test of the bound and the unchanged `ValueError` cases (REQ-002; REQ-003; `tests/rag/test_rag_repository.py`).
   - [ ] Create the real-extension integration test; verify once locally that it fails on the pre-fix shape by temporarily restoring the old SQL, then restore the fix (REQ-001; REQ-003; `tests/integration/test_rag_repository_vec0.py`).
3. **Phase 3: Documentation**
   - [ ] Record the vec0 query-shape constraint and the orphan-row property in the SearchStage KNN statement (REQ-004; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); the `mcp_rag_pipeline` binary needs the normal rebuild and deploy. Then run the fast validation gates and the targeted suites (REQ-001; `scripts/rag/repository.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/repository.py` | Unit (mock) and integration (real vec0) | `uv run pytest tests/rag/test_rag_repository.py tests/integration/test_rag_repository_vec0.py -v` | all pass; the integration test passes with the extension present and is skipped otherwise |
| `tests/integration/test_rag_repository_vec0.py` | Negative check | temporarily restore the old `_SQL_VEC`, run the integration test, then restore | the test fails with the constraint error on the old shape (not committed) |
| `scripts/rag/` | Regression | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` | all pass (1493 passed at baseline) |
| all changed Python files | Lint and types | `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | no finding |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Docs consistency | `uv run python tools/check_docs_consistency.py --domain rag` | exit 0 |
| whole diff | Gates and coverage | `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 | no Fail; diff-cover reaches `--fail-under=90` on the changed lines |
| production (operator, after deploy) | Manual | re-run the rag pipeline probe and read the search diagnostics | no `search degraded: N vector errors` warning for embedded queries |

## Risks
- **Risk**: the vec0 bound applies before the JOINs, so orphan `chunks_vec` rows shorten results below `top_k` (high likelihood only where orphans exist) → **Mitigation**: documented as a property (REQ-004), pinned by a test, and UNK-03 measures the production orphan count; a candidate-doubling loop is a later issue if the count is material.
- **Risk**: a configured `top_k` above 4096 fails the leg even after the shape fix (low likelihood: the default is 5) → **Mitigation**: `k` is bounded to 4096 (REQ-002) and tested.
- **Risk**: the integration test is skipped where the extension file is absent (CI), so a CI run would not catch a regression → **Mitigation**: the unit test pins the bound in CI; the integration test runs on every host that has the extension, including the development host and the validation run of this Plan.
- **Risk**: a different sqlite-vec build rejects the subquery form → **Mitigation**: the form is already used in production by the memory retriever on the same extension; the integration test pins it for this host's build.
- **Risk**: the fix reaches production only after the binary rebuild and deploy → **Mitigation**: Phase 4 is an explicit hand-off and the post-deploy probe is listed in the Validation plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the KNN query with the vec0 subquery shape and bound `k` in `scripts/rag/repository.py` | Completed | — | 20261222-160609 |  |
| 2 | Add the bound unit test and the real-extension integration test | Completed | — | 20261222-160609 |  |
| 3 | Record the vec0 constraint in `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Completed | — | 20261222-160638 |  |
| 4 | Deploy hand-off and verification gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-155047_1_scripts_rag_repository.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-155047_4_docs_21_rag_rag_03_04_query_pipeline-search-stages.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-215452_ragvec002_vec0-knn-join-limit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-152543
- **Evidence revision**: 1ce800106462dce4c7f1c05ee11d385612f37f9d
- **Related target files**: `scripts/rag/repository.py`, `tests/rag/test_rag_repository.py`, `tests/integration/test_rag_repository_vec0.py`, `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; failure and accepted shapes verified by execution against the real extension (Step 2) | `scripts/rag/repository.py` | 1, 4 | AC-1, AC-2, AC-3 | `tests/rag/test_rag_repository.py`, `tests/integration/test_rag_repository_vec0.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (public contract); vec0 maximum k and orphan-row shortfall verified by execution (Step 2) | `scripts/rag/repository.py` | 1, 4 | AC-1, AC-2, AC-3 | `tests/rag/test_rag_repository.py`, `tests/integration/test_rag_repository_vec0.py` | Derived from confirmed evidence |
| REQ-002 | Constraints (public contract); vec0 maximum k and orphan-row shortfall verified by execution (Step 2) | `tests/rag/test_rag_repository.py` | 2 | AC-3, AC-5 | `tests/rag/test_rag_repository.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes and Testing Expectations; no committed test runs the SQL against vec0 (Step 2) | `tests/rag/test_rag_repository.py` | 2 | AC-3, AC-5 | `tests/rag/test_rag_repository.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; failure and accepted shapes verified by execution against the real extension (Step 2) | `tests/integration/test_rag_repository_vec0.py` | 2 | AC-1, AC-4 | `tests/integration/test_rag_repository_vec0.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes and Testing Expectations; no committed test runs the SQL against vec0 (Step 2) | `tests/integration/test_rag_repository_vec0.py` | 2 | AC-1, AC-4 | `tests/integration/test_rag_repository_vec0.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; no document states the constraint (Step 2) | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | 3 | AC-6 | Validation plan row 5 (docs consistency check) | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-155047 -->
