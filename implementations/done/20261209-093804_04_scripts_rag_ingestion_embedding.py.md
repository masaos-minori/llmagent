## Goal
Make `EmbeddingService.get_embedding` apply the shared helper instead of its duplicate non-empty check, so the ingestion path uses the same contract as the query path.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Depends on the row 1 document. A `ValueError` raised inside the retry loop is already caught (`scripts/rag/ingestion/embedding.py:58-62`), logged, retried, and ends as `None`, which `embed_and_store` maps to `IngestionFailureReason.EMBEDDING_FAILED`; the Plan keeps that vocabulary (Out of Scope).
- Corrected at execution (20261209): the pins at `tests/rag/ingestion/test_ingester.py:470-486` and `:748-788` return a wrong-size vector through the real HTTP response path and assert `VALIDATION_FAILED` without a retry, so the helper is applied with element rules only (no expected dimension) in `get_embedding`; the length is enforced by the later `validate_embedding_blob` call, which uses the same shared contract (Plan D5 kept).

## Design decisions
- Apply the helper inside `get_embedding` right after the non-empty check; keep the later `validate_embedding_blob` call in `embed_and_store` (`:106-108`) as the second line of defense.
- Reuse the row 3 message mappings so both response paths read the same.

## Alternatives considered
Calling `rag.llm_client.get_embedding` from the ingestion service was rejected: it is async and ingestion is synchronous with its own retry policy.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`
### Procedure
- In `scripts/rag/ingestion/embedding.py`, import `first_element_violation` (new) and `get_embedding_dims`.
- After the `missing or empty 'embedding' field in response` check (`:55-56`), call the helper with `expected_dims=get_embedding_dims()` and raise `ValueError` with the row 3 wording on a violation, before `return embedding`.
### Method
- No change to the retry count, sleep policy, or the exception tuple.
### Details
- `get_embedding_dims` comes from `db.store_protocols` (`rag` -> `db` is allowed); the file already imports `validate_embedding_blob` from it.

## Compatibility considerations
Ingestion tests that return `[0.1] * get_embedding_dims()` (`tests/rag/ingestion/test_rag_ingestion_pipeline.py:249`, `:296`, `:377`, `:437`, `:465`) stay valid; tests that return empty lists stay `EMBEDDING_FAILED` (`tests/rag/ingestion/test_ingester.py:323`, `:405`).

## Security considerations
Same as row 3: malformed provider output is rejected before BLOB packing.

## Rollback considerations
Revert the commit; no persisted state.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_rag_ingestion_pipeline.py tests/rag/ingestion/test_ingester.py`
- `uv run ruff format scripts/rag/ingestion/embedding.py`; `uv run ruff check scripts/rag/ingestion/embedding.py`; `uv run mypy scripts/rag/ingestion/embedding.py`; `uv run radon cc -s scripts/rag/ingestion/embedding.py` (`get_embedding` stays at or below B)

## Completion criteria
- The ingestion response path rejects wrong-length and boolean-containing vectors; the `EMBEDDING_FAILED` and `VALIDATION_FAILED` pins in `tests/rag/ingestion/test_ingester.py` pass unchanged.

## Out of Scope
Changing `IngestionFailureReason`; the artifact-generation changes of the sibling plan (this file is reference-only there).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Tests: Existing call-site tests in `tests/rag/ingestion/test_rag_ingestion_pipeline.py` are the pins; add a wrong-length response case there only if the implementer finds no equivalent (this file is not a separate target row). | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 4 | Documentation: Documented by the row 16 document. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-001 (one contract), REQ-002 (ingestion response check)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/rag/ingestion/embedding.py`
