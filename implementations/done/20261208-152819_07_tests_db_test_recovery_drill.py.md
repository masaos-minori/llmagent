## Goal

Update the pinned verification-block assertion for the new report fields and prove that a drifted or unverified RAG report fails the domain in the drill artifact (`REQ-004`).

## Scope
**Release unit**: typed probe results with their characterization tests

The RAG verification cases of `tests/db/test_recovery_drill.py`; production code of the drill is unchanged.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Verified: the drill builds `verification["rag_consistency"]` from `check_rag_consistency`, the three unverified flags and `rag_is_consistent`; the existing case patches `db.recovery_drill.check_rag_consistency` with `fk_unverified=True`.
- The earlier session-mode cases added by the vector-schema-mode Plan stay unchanged.

## Design decisions

- Parametrize the unverified case over `fk_unverified`, `embedding_unverified`, `schema_unverified`, `schema_mismatch=True` and `unverified_url_probes=("chunk_url_counts",)`; each makes the domain fail.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`tests/db/test_recovery_drill.py`

### Procedure
- Extend the pinned case to the parametrized form.
- If the drill's `verification["rag_consistency"]` expression needs the new flags, report it as an additional target (`Blocked`) instead of editing `recovery_drill.py`; `rag_is_consistent` already covers them through `_CHECKS`.

### Method
- Build the report with `RagConsistencyReport(...)` using the new keyword fields.

### Details
- Run the whole file to confirm the session cases still pass.

## Compatibility considerations

Test-only.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_recovery_drill.py`.

## Completion criteria

- The drill artifact marks the RAG domain failed for each unverified or drifted report.

## Out of Scope

- Changing `recovery_drill.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Verification-only cycle: test change already landed in commit 6597320da; stale check clean; pinned verification-block assertions updated for the overall state. Files: tests/db/test_recovery_drill.py |
| 2 | Add or update tests per Validation plan | Completed | 20261208-232701 | 20261208-232711 | Targeted run: tests/db/test_recovery_drill.py 27 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-232701 | 20261208-232711 | ruff format/check clean, check_test_taxonomy.py pass, mypy CI invocation does not cover tests/db. Batch verification run 287 passed; diff-cover N/A: no line changed by this cycle |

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
- **Requirement ID**: `REQ-004` (verification block and overall state)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `tests/db/test_recovery_drill.py`
