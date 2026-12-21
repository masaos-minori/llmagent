## Goal
Make the module function `get_embedding` read the vector through the shared helpers while it still raises `ValueError` (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/rag/llm_client.py` and its companion test file change; the request, retry policy, and element and length checks stay as they are.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- Procedures 01 and 03 (earlier `seq`) add `parse_http_json_value` and `embedding_from_payload`; they are used here by name only.

## Design decisions
- Decode with `parse_http_json_value`, take the candidate vector from `embedding_from_payload`, and keep the module's own exception type, message, and failure classification.
- The element and length checks after the read are untouched.

## Alternatives considered
- Calling `embedding_from_payload` on `.json()`: rejected, the module decodes from `.content` like its siblings.

## Implementation
### Target file
`scripts/rag/llm_client.py`

### Procedure
1. In `get_embedding` (line 273), replace `embedding = parse_http_json(resp).get("embedding")` (line 292) with `embedding = embedding_from_payload(parse_http_json_value(resp))`.
2. Change the guard to `if embedding is None: raise ValueError("missing or empty 'embedding' field in embed response")`; the `first_element_violation(embedding, get_embedding_dims())` block and its two messages stay.
3. Import `parse_http_json_value` and `embedding_from_payload` next to the existing `parse_http_json` and `first_element_violation` imports; keep `parse_http_json` because the chat paths in this module still use it (`rg parse_http_json scripts/rag/llm_client.py`).

### Method
- Only the embed function changes; the chat and summarization functions that use `parse_http_json` are not touched.

### Details
- The one production caller is `scripts/rag/stages/search.py` line 87; its signature does not change.
- Coverage of this module is 84% at baseline; the new cases must cover every changed line (diff-cover threshold 90%).

### Companion test files
- `tests/rag/test_llm_client_timeout.py`
  - Procedure: near `_EMBED_BODY` (line 75) and `_make_fake_client` (line 78) add a list-shape body and a case where `get_embedding` returns the flat vector; add a rejected-shape case (two objects) asserting `ValueError` with the existing message, and keep the length and element cases unchanged.
  - Validation: `uv run pytest tests/rag/test_llm_client_timeout.py tests/rag/test_rag_stages.py tests/rag/test_stage_observability.py -q`.

## Compatibility considerations
- A list-shape reply changes from `ValueError` to success; every other outcome and message is identical.

## Security considerations
- An unrecognized shape stays a failure (`None` from the normalizer), so a reply with several vectors is never accepted.

## Rollback considerations
N/A: revert the commit; production hosts pick the change up only after a deploy, so reverting before a deploy has no runtime effect.

## Validation plan
- `uv run pytest tests/rag/test_llm_client_timeout.py tests/rag/test_rag_stages.py tests/rag/test_stage_observability.py -q`
- `uv run ruff check` and `uv run mypy` on the two files; `uv run lint-imports`

## Completion criteria
- `get_embedding` returns the vector for both shapes and raises `ValueError` for an unrecognized shape, a wrong length, and a bad element with the existing messages (AC-5).

## Out of Scope
- Request body, `EMBEDDING_PATH`, `build_embed_url`, `embed_retry`, and `embed_workers`; the other consumers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-173728 | 20261221-173728 | Files: scripts/rag/llm_client.py, tests/rag/test_llm_client_timeout.py. Stale check clean (Step 2). |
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
- **Requirement ID**: `REQ-004` (RAG query embedder reads both shapes)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `scripts/rag/llm_client.py`, `tests/rag/test_llm_client_timeout.py`
