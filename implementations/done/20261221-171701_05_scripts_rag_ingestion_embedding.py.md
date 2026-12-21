## Goal
Make `EmbeddingService.get_embedding` read the vector through the shared helpers while its retry and `None` semantics stay unchanged (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/rag/ingestion/embedding.py` and its companion test file change; the request, retry policy, and element and length checks stay as they are.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- Procedures 01 and 03 (earlier `seq`) add `parse_http_json_value` and `embedding_from_payload`; they are used here by name only.
- `EmbeddingService.get_embedding` is called by `embed_and_store` and by the benchmark tool; the signature does not change.

## Design decisions
- Decode with `parse_http_json_value`, take the candidate vector from `embedding_from_payload`, and keep the module's own exception type, message, and failure classification.
- The element and length checks after the read are untouched.

## Alternatives considered
- Keeping `parse_http_json` and adding a list branch inline: rejected, it would duplicate the shape rule in four places.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
1. In `get_embedding` (line 55), replace `data = parse_http_json(resp)` (line 67) with `payload = parse_http_json_value(resp)` and `embedding = data.get("embedding")` (line 68) with `embedding = embedding_from_payload(payload)`.
2. Change the guard to `if embedding is None: raise ValueError("missing or empty 'embedding' field in response")` (the normalizer already rejects non-list and empty vectors); keep the `first_element_violation(embedding)` block and the `return embedding` unchanged.
3. Update the imports: replace `parse_http_json` with `parse_http_json_value` from `shared.json_utils` and add `embedding_from_payload` to the existing `shared.vector_validation` import; remove `parse_http_json` from the import only if no other use remains (`rg parse_http_json scripts/rag/ingestion/embedding.py`).

### Method
- The `except (httpx.RequestError, httpx.HTTPStatusError, ValueError)` clause is unchanged, so an unrecognized shape is retried and then ends as `None`, the same as the old object-only failure.

### Details
- This is the highest-churn file (6 commits in 30 days): keep the edit to the one read site and the import lines.
- The old message text is kept, so log assertions on `missing or empty 'embedding' field` still match.

### Companion test files
- `tests/rag/ingestion/test_ingester.py`
  - Procedure: next to `_fake_embed_resp` (lines 250-256) add a helper or parametrization returning `orjson.dumps([{"index": 0, "embedding": [embedding]}])`; add a success case in `TestEmbedAndStore` (line 277) for the list shape (nested vector) and one for an unrecognized shape (two objects) that ends as the existing embedding failure after retries (patch `time.sleep` as the existing retry tests do).
  - Validation: `uv run pytest tests/rag/ingestion/test_ingester.py -q`; the existing object-shape cases must pass unchanged.

## Compatibility considerations
- Object-shape responses behave as before; only a list-shape reply changes from failure to success.

## Security considerations
- An unrecognized shape stays a failure (`None` from the normalizer), so a reply with several vectors is never accepted.

## Rollback considerations
N/A: revert the commit; production hosts pick the change up only after a deploy, so reverting before a deploy has no runtime effect.

## Validation plan
- `uv run pytest tests/rag/ingestion tests/rag/test_stage_observability.py -q`
- `uv run ruff check` and `uv run mypy` on the two files; `uv run lint-imports`

## Completion criteria
- `get_embedding` returns the vector for both shapes and `None` after the retries for an unrecognized shape (AC-4).
- No `.get("embedding")` remains in the file.

## Out of Scope
- Request body, `EMBEDDING_PATH`, `build_embed_url`, `embed_retry`, and `embed_workers`; the other consumers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-173728 | 20261221-173728 | Files: scripts/rag/ingestion/embedding.py, tests/rag/ingestion/test_ingester.py. Stale check clean (Step 2). |
| 2 | Add or update the companion tests per Validation plan | Completed | 20261221-173728 | 20261221-173728 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-173728 | 20261221-173728 |  |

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
- **Requirement ID**: `REQ-003` (ingestion embedder reads both shapes)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `scripts/rag/ingestion/embedding.py`, `tests/rag/ingestion/test_ingester.py`
