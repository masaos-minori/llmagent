## Goal

Return typed outcomes from the probes: URL-count probes report unverified instead of `{}`, the dimension check scans every vector row in one statement, and fingerprint drift is distinguished from a probe that could not run (`REQ-001` to `REQ-003`).

## Scope
**Release unit**: typed probe results with their characterization tests

`_safe_url_count_query`, `_collect_url_counts_and_mismatches`, `_check_embedding_dimension`, `_check_schema_recognition`. The recording and the overall state are in the consistency procedure.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Verified: `_safe_url_count_query` returns `{}` on any exception (so a failed probe reads as no mismatch); `_check_embedding_dimension` reads `LIMIT 1`; `_check_schema_recognition` lets `assert_matches` raise `RuntimeError` on drift, which `except sqlite3.Error` in the caller does not catch, so no report is built.
- `scripts/shared/schema_fingerprint.py` is not modified (shared is a leaf layer); the drift is caught at the probe layer.
- Callers changed in the same unit: `scripts/db/rag_consistency.py` (consistency procedure) and the pinned tests (characterization procedure).

## Design decisions

- `_safe_url_count_query(db, sql) -> tuple[dict[str, int], bool]` returns `(counts, verified)`; on `sqlite3.Error` it returns `({}, False)`.
- `_collect_url_counts_and_mismatches(db) -> tuple[dict[str, dict[str, int]], tuple[str, ...]]` returns the mismatch map and the names of the unverified probes (`chunk_url_counts`, `vec_url_counts`, `fts_url_counts`); when any probe is unverified the mismatch map is built only from the verified probes.
- `_check_embedding_dimension(db, expected_dims) -> tuple[int, tuple[int, ...]]` runs one statement `SELECT chunk_id, COUNT(*) OVER () FROM chunks_vec WHERE length(embedding) IS NOT ? ORDER BY chunk_id LIMIT 10` (parameter `expected_dims * 4`), returning the total mismatching row count and the bounded sample; an empty table returns `(0, ())`.
- `_check_schema_recognition(db) -> str` returns `ok`, `unknown` (no `documents` table) or `drift` (the `RuntimeError` of `assert_matches`); a `sqlite3.Error` still propagates and becomes `schema_unverified` in the caller.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`scripts/db/rag_consistency_queries.py`

### Procedure
- Rewrite the four functions as in Design decisions; update their docstrings (the `{}` fallback no longer exists).
- Keep `_collect_affected_identifiers` and the other probes unchanged.

### Method
- Catch `sqlite3.Error` only in the URL-count probe (the previous blanket `except Exception` hid programming errors).
- Keep the SQL parameterized.

### Details
- `rg -n '_safe_url_count_query|_check_embedding_dimension|_check_schema_recognition|_collect_url_counts_and_mismatches' scripts tests` lists every caller to update.
- The module is 10754 B, under the 32768 B gate.

## Compatibility considerations

Return types change; the only production caller is `check_rag_consistency` (same unit).

## Security considerations

N/A: read-only queries; no vector content is returned (ids and counts only).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_rag_consistency.py` at the end of the release unit.

## Completion criteria

- A failed URL-count probe is reported unverified; a malformed vector after a valid first row is counted and sampled; drift is returned as `drift`.

## Out of Scope

- Embedding value validation (ragrem009).
- Changing which findings are fatal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Verification-only cycle: change already landed in commit 6597320da; stale check clean; typed probe results replace the {} fallback, all-row embedding-length check, schema-drift outcome separated from probe failure. Files: scripts/db/rag_consistency_queries.py |
| 2 | Add or update tests per Validation plan | Completed | 20261208-232701 | 20261208-232711 | No test change by this procedure. Targeted run: tests/db/test_rag_consistency.py 97 passed (pinned {}-fallback tests updated in the landed commit) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-232701 | 20261208-232711 | ruff format/check clean, bandit no medium+ findings, mypy CI invocation shows no finding in this file. Batch verification run 287 passed; diff-cover N/A: no line changed by this cycle |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (typed probe results, all-row dimension check, structured drift)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `scripts/db/rag_consistency_queries.py`
