## Goal
Make `_fetch_embedding` read the vector through the shared helpers while an undecodable or unrecognized reply stays `INVALID_RESPONSE` (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/agent/memory/embedding_client.py` and its companion test file change; the request, retry policy, and element and length checks stay as they are.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- Procedures 01 and 03 (earlier `seq`) add `parse_http_json_value` and `embedding_from_payload`; they are used here by name only.

## Design decisions
- Decode with `parse_http_json_value`, take the candidate vector from `embedding_from_payload`, and keep the module's own exception type, message, and failure classification.
- The element and length checks after the read are untouched.

## Alternatives considered
- Treating a list body as `ValueError` here: rejected, that is the current defect.

## Implementation
### Target file
`scripts/agent/memory/embedding_client.py`

### Procedure
1. In `_fetch_embedding` (line 56), replace `data = parse_http_json(resp)` (line 65) with `payload = parse_http_json_value(resp)` and `embedding = data.get("embedding")` (line 66) with `embedding = embedding_from_payload(payload)`.
2. Replace `if isinstance(embedding, list):` with `if embedding is not None:`; the violation branch and the final `logger.warning("embed response missing 'embedding' field")` branch stay (the latter now also covers an unrecognized shape).
3. Update the imports (`parse_http_json_value`, `embedding_from_payload`); drop `parse_http_json` only if unused afterwards.

### Method
- The `except ValueError` clause (line 101) is the classification for a decode failure and stays the path for undecodable bodies.

### Details
- Two existing tests (lines 164 and 183) set only `mock_resp.json.return_value` and have no `.content`; they pass through the decode failure: `orjson.loads` on a `Mock` raises `orjson.JSONDecodeError`, a `ValueError`, which the helper converts as `parse_http_json` does (verified in Step 3a). Run them first after the edit; they must stay green without edits.
- Coverage baseline 93% (missing 85-86, 97-98, 107-108, 177-178).

### Companion test files
- `tests/agent/memory/test_embedding_client.py`
  - Procedure: add a list-shape success case (nested vector, length equal to `get_embedding_dims()`) beside the case at line 144, and rejected-shape cases (two objects, two inner vectors) asserting `invalid_response`; leave the two `.json`-only cases (lines 164, 183) unchanged.
  - Validation: `uv run pytest tests/agent/memory/test_embedding_client.py -q`.

## Compatibility considerations
- Object-shape replies behave as before; undecodable bodies, HTTP errors, and wrong lengths keep their classifications.

## Security considerations
- An unrecognized shape stays a failure (`None` from the normalizer), so a reply with several vectors is never accepted.

## Rollback considerations
N/A: revert the commit; production hosts pick the change up only after a deploy, so reverting before a deploy has no runtime effect.

## Validation plan
- `uv run pytest tests/agent/memory/test_embedding_client.py tests/agent/memory -q`
- `uv run ruff check` and `uv run mypy` on the two files; `uv run lint-imports`

## Completion criteria
- The client returns a successful `EmbeddingResult` for both shapes; an undecodable body, an unrecognized shape, a wrong length, and a bad element each stay `invalid_response`, including the two `.json`-only cases (AC-6).

## Out of Scope
- Request body, `EMBEDDING_PATH`, `build_embed_url`, `embed_retry`, and `embed_workers`; the other consumers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-173728 | 20261221-173728 | Files: scripts/agent/memory/embedding_client.py, tests/agent/memory/test_embedding_client.py. Stale check clean (Step 2). |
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
- **Requirement ID**: `REQ-005` (memory embedding client reads both shapes)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `scripts/agent/memory/embedding_client.py`, `tests/agent/memory/test_embedding_client.py`
