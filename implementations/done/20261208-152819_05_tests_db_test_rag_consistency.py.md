## Goal

Replace the tests that pin the empty-result-as-clean behavior and add per-outcome, malformed-vector, schema-drift and overall-state tests (`REQ-001` to `REQ-004`).

## Scope
**Release unit**: typed probe results with their characterization tests

`tests/db/test_rag_consistency.py` only (the file is named by three code rows, so it is its own procedure).

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Verified: `test_missing_documents_table_returns_empty_mismatches` pins the `{}` fallback that REQ-001 replaces and is updated, not preserved.
- The fixtures build an in-memory RAG database with plain stand-ins for the vec0 and fts tables; the all-row dimension test inserts raw float32 blobs of the wrong length.

## Design decisions

- One test class per concern: URL-count outcomes, all-row dimension, schema drift, overall state.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`tests/db/test_rag_consistency.py`

### Procedure
- Update the pinned fallback test to expect `unverified_url_probes` for all three probes when the `documents` table is missing.
- Add success / mismatch / unverified cases for the chunk, vector and FTS URL-count probes (force a failure by dropping the joined table).
- Add `test_malformed_vector_after_a_valid_first_row_is_counted` (new): the first row has the right length, a later row does not; the count and the bounded `chunk_id` sample (at most 10) are reported.
- Add schema-drift cases: an extra column makes `schema_mismatch` true and `schema_unverified` false; a probe `sqlite3.Error` makes `schema_unverified` true and `schema_mismatch` false.
- Add overall-state cases: clean -> `verified` and `is_consistent` true; a confirmed finding -> `inconsistent`; an unverified probe -> `unavailable` and `is_consistent` false.

### Method
- Reuse `_make_rag_db` and the existing report helpers.

### Details
- Do not weaken the existing severity tests.

## Compatibility considerations

Test-only.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_rag_consistency.py tests/db/test_db_recovery.py`.

## Completion criteria

- The new and updated tests pass against the models, queries and consistency procedures.

## Out of Scope

- Production changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Verification-only cycle: test change already landed in commit 6597320da; stale check clean; pins updated and new per-probe-outcome/drift/overall-state cases present. Files: tests/db/test_rag_consistency.py |
| 2 | Add or update tests per Validation plan | Completed | 20261208-232701 | 20261208-232711 | Targeted run: tests/db/test_rag_consistency.py 97 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-232701 | 20261208-232711 | ruff format/check clean, check_test_taxonomy.py pass, mypy CI invocation does not cover tests/db (outside its files scope). Batch verification run 287 passed; diff-cover N/A: no line changed by this cycle |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` (characterization and new tests)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `tests/db/test_rag_consistency.py`
