## Goal

Validate the embedding the provider returns through the shared vector contract in `_fetch_embedding`, so a non-finite, boolean, non-numeric or wrong-length vector is refused as `INVALID_RESPONSE` with a logged cause instead of being converted and entering the event write path (`REQ-002`; `AC-002`).

## Scope
**Release unit**: N/A: not part of a release unit

One validated branch inside `_fetch_embedding` and two new imports.

## Assumptions

- Verified 20261210: `_fetch_embedding` is at `scripts/agent/memory/embedding_client.py:52-86`; its success branch (lines 61-65) accepts any non-empty list and converts with `[float(v) for v in embedding]`, which accepts `True` as `1.0`, accepts `nan` and `inf`, and raises an uncaught `TypeError` for a string or `None` element (`float(None)`), so a malformed response can escape the function rather than return an error kind.
- `EmbeddingErrorKind.INVALID_RESPONSE` exists (`scripts/agent/memory/types.py:36`) and the module already returns it for a missing field (lines 66-69) and for a JSON failure (lines 81-84), so the refusal shape is already in this function.
- `first_element_violation(values, expected_dims=...)` from `scripts/shared/vector_validation.py` is the shared helper the Plan names; the expected dimension comes from `db/store_protocols.py:get_embedding_dims()` (line 27), the single definition of the dimension, matching `config/agent.toml:138` (`memory_embed_dim = 1024`) and the session schema built with `get_embedding_dims()`.
- `agent` may import `shared` and `db` under `.importlinter`; `uv run lint-imports` checks it (10 contracts kept at 20261210).

## Design decisions

- Refuse, do not raise: the function's contract is `EmbeddingResult` with an `error_kind`, and the circuit-breaker and retry behavior depend on that shape, so a violation returns `success=False, error_kind=EmbeddingErrorKind.INVALID_RESPONSE` and logs the fault rather than raising.
- Validate the raw provider list before `float()` conversion: converting first is what turns `None` into an uncaught `TypeError` and `True` into an accepted `1.0`.
- The non-empty guard is dropped in favor of the shared length rule: an empty list is a `LENGTH` fault with `observed=0`, so one rule replaces the `and embedding` condition.

## Alternatives considered

- Validate at `write_ops.save_event`: rejected, `REQ-002` names the provider response as a validation point, and a refused response must reach the caller as a typed failure so the embedding-failure counters and status reporting keep working.
- Add a Memory-side expected-dimension field to `EmbeddingClientConfig`: rejected for this Plan, `scripts/agent/memory/ingestion.py` builds the client from `memory_embed_url` and the timeout only, and `memory_embed_dim` has no reader in `scripts/`; reading the dimension from `db/store_protocols.py` is the shape the Plan's Reference Files state.

## Implementation
### Target file
`scripts/agent/memory/embedding_client.py`

### Procedure
- Add `from shared.vector_validation import first_element_violation` and `from db.store_protocols import get_embedding_dims` to the import block (module imports are at lines 7-15).
- In `_fetch_embedding`, replace the success branch (lines 61-69) with: when `isinstance(embedding, list)`, compute `violation = first_element_violation(embedding, expected_dims=get_embedding_dims())`; on a violation, log `EmbeddingClient._fetch_embedding rejected response: {violation.fault} (expected {get_embedding_dims()}, observed {len(embedding)})` and return `EmbeddingResult(success=False, error_kind=EmbeddingErrorKind.INVALID_RESPONSE)`; otherwise return `EmbeddingResult(success=True, embedding=[float(v) for v in embedding])`. When the value is not a list, keep the existing logged `INVALID_RESPONSE` return.
- Keep every other branch (`HTTPStatusError`, `RequestError`, `ValueError`, `HTTPError`) unchanged.

### Method
- No signature change: `_fetch_embedding(text, http, embed_url)` and `EmbeddingClient.fetch` keep their shapes, so `scripts/agent/memory/ingestion.py` and `scripts/agent/memory/injection.py` call sites are untouched.

### Details
- After the shared check passes, every element is a finite `int`/`float` inside the float32 range, so the retained `[float(v) for v in embedding]` conversion cannot raise.
- The log line names the fault class and the dimension only; the vector contents are not logged (the shared contract never carries them).

### Companion test files
- `tests/agent/memory/test_embedding_client.py`
  - Procedure: add the `db.store_protocols` dimension accessor to the module's import block, change the valid-response fixture from `[0.1, 0.2, 0.3]` to `[0.1] * get_embedding_dims()` in `test_valid_response_returns_embedding` (line 141) and in the retry tests that assert a successful embedding, then add a `TestMalformedResponse` (new) class with `max_retries = 0` cases for a `nan` element, an `inf` element, a `True` element, a `"0.1"` string element and a three-element list, each asserting `result.success is False` and `result.error_kind == "invalid_response"`.
  - Validation: `uv run pytest tests/agent/memory/test_embedding_client.py` passes; each new case fails against the pre-change code (the `nan`, `inf` and `True` responses return `success=True`, and the string element raises `TypeError`).

## Compatibility considerations

- Response-shape behavior change for the caller: a provider reply whose length differs from `get_embedding_dims()` now returns `INVALID_RESPONSE`. Nothing in `scripts/` produces embeddings other than this client (`rg -w memory_embed_dim scripts/` has no reader), and the Memory write path stores what this client returns, so the two rows land consistently.
- The companion test fixtures must change in the same commit: the retained tests currently pin a 3-element success response, which the shared length rule rejects.

## Security considerations

- `NaN` and `Infinity` in a stored embedding are only detectable after the write, by `scripts/db/session_consistency.py` counting non-finite vectors; refusing them here keeps them out of `episodic_events_vec` and out of the KNN query blob built from the same client.

## Rollback considerations

- N/A: revert the commit together with its companion test row; a partial revert leaves `test_valid_response_returns_embedding` failing.

## Validation plan

- `uv run pytest tests/agent/memory/test_embedding_client.py tests/agent/memory/test_memory_layer.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.
- `uv run lint-imports`.

## Completion criteria

- `_fetch_embedding` contains no unvalidated `float()` conversion of provider data, the five malformed cases return `INVALID_RESPONSE`, and the module's retained tests pass with a `get_embedding_dims()`-length fixture.

## Out of Scope

- Blob packing validation (`scripts/agent/memory/mapper.py`, Plan row 8) and the KNN query validation path (`scripts/agent/memory/retriever.py`, Plan row 11).
- Adding a `memory_embed_dim` reader to the config builder or `MemoryConfig`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-100249 | 20261210-100425 | Files: scripts/agent/memory/embedding_client.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-100425 | 20261210-100425 | companion test_embedding_client.py: 11 success fixtures realigned to get_embedding_dims, TestMalformedResponse added with 5 parametrized cases; 45 tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-100425 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-100425 | 20261210-100425 | N/A: no documentation row cites this file |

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
- **Requirement ID**: `REQ-002` (reject malformed vectors at the provider response through the shared helper), `REQ-007` (regression tests)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/embedding_client.py`, `tests/agent/memory/test_embedding_client.py`
