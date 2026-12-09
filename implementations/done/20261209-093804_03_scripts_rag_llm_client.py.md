## Goal
Make the provider-response check in `get_embedding` enforce the configured element count and reject `bool`, using the shared helper, with the finite/range message preserved.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Depends on the row 1 document. `rag` may import `db` (`.importlinter`), so `get_embedding_dims` is imported from `db.store_protocols`; the helper receives it as an argument.
- The length check runs before the element check. Fixtures that return short vectors with a bad element (`tests/rag/test_llm_client_timeout.py:139-140`) therefore must become full length; that is owned by the row 12 document, and the caller fixtures by rows 26 and 27.
- The rerank-trust plan edits `cross_encoder_rerank` in the same file; this row touches only `get_embedding` (additive).

## Design decisions
- Keep `missing or empty 'embedding' field in embed response` for a non-list or empty value, then call `first_element_violation` with `expected_dims=get_embedding_dims()`.
- `LENGTH` -> `ValueError(f"embedding length {observed} does not match the configured dimension {expected}")`; every element fault keeps `invalid embedding element at index {i}: {v!r} (must be finite and within float32 range)` so the `index N` pins stay valid (D4, D5).

## Alternatives considered
Checking the length after the elements was rejected: it would let a long bad vector spend a full element scan before the cheap rejection.

## Implementation
### Target file
`scripts/rag/llm_client.py`
### Procedure
- In `scripts/rag/llm_client.py`, import `first_element_violation` (new) and `get_embedding_dims`.
- Replace the loop at `scripts/rag/llm_client.py:300-309` with the helper call and the two message mappings.
- Remove `_FLOAT32_MAX` (`scripts/rag/llm_client.py:65`) and `import math` if no other use remains (`rg` first).
### Method
- The `ValueError` type is unchanged, so the search stage still degrades a bad query embedding and continues (`scripts/rag/stages/search.py:91`).
### Details
- Do not log the vector; the message names only the lengths or one element.

## Compatibility considerations
Behavior change by design: a response whose length differs from `get_embedding_dims()` is now rejected at the boundary instead of reaching storage. Test fixtures with short vectors are updated in rows 12, 26, and 27 (same release unit).

## Security considerations
Rejecting malformed provider output earlier narrows the trust boundary; no vector content in messages.

## Rollback considerations
Revert the commit; no persisted state.

## Validation plan
- `uv run pytest tests/rag/test_llm_client_timeout.py tests/rag/test_rag_stages.py tests/rag/test_stage_observability.py`
- `uv run ruff format scripts/rag/llm_client.py`; `uv run ruff check scripts/rag/llm_client.py`; `uv run mypy scripts/rag/llm_client.py`; `uv run radon cc -s scripts/rag/llm_client.py` (`get_embedding` stays at or below B)

## Completion criteria
- A short, long, or boolean-containing response raises `ValueError` at the boundary; the finite/range pins stay green; no float32 constant remains in the file.

## Out of Scope
Changing the embedding model, the dimension constant, or the ingestion failure-reason vocabulary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Tests: Covered by the row 12, 26, and 27 documents. | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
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
- **Requirement ID**: REQ-002 (response boundary applies the shared contract), REQ-008
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/rag/llm_client.py`
