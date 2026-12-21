## Goal
Add a decode helper next to `parse_http_json` that returns the decoded JSON value of an HTTP response of any type, so the embed consumers can read a list body (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/shared/json_utils.py` and its companion test file change. `parse_http_json` and its 9 importing modules stay as they are.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- The `content` attribute is `bytes` for `httpx.Response`; `orjson.loads` also accepts `str` and `bytearray`, and raises `orjson.JSONDecodeError` (a `ValueError` subclass) otherwise.

## Design decisions
- The helper `parse_http_json_value` (new) mirrors `parse_http_json` exactly except the final dict check, so every consumer keeps its current `ValueError` classification.
- It lives in `shared` (leaf layer, imports only `orjson` which the module already imports), so no import contract changes.

## Alternatives considered
- Relaxing `parse_http_json` to any JSON value: rejected, 9 importing modules rely on its dict contract.
- Each consumer calling `orjson.loads` itself: rejected, repeats the decode drift the existing docstring was written to prevent.

## Implementation
### Target file
`scripts/shared/json_utils.py`

### Procedure
1. Add `parse_http_json_value` (new) directly after `parse_http_json` (line 146 to 167).
2. Signature: `def parse_http_json_value(resp: Response) -> Any`, with a docstring naming the difference from `parse_http_json` and the `ValueError` contract.
3. Do not touch `parse_http_json`.

### Method
- Body: `try: return orjson.loads(resp.content)` / `except orjson.JSONDecodeError as exc: raise ValueError(f"Invalid JSON: {exc}") from exc`, the same message prefix as `parse_http_json` so existing `match="Invalid JSON"` style assertions keep one wording.
- `Response` and `Any` are already imported in the module (`parse_http_json` uses both).

### Details
- A non-bytes `content` such as a `Mock` attribute makes `orjson.loads` raise `orjson.JSONDecodeError` (verified in Step 3a with `orjson.loads(Mock().content)`; its MRO includes `ValueError`), so the existing conversion to `ValueError` covers it and `tests/agent/memory/test_embedding_client.py` lines 164 and 183 keep ending `invalid_response`. Do not widen the `except`.
- Export: the module has no `__all__` check needed beyond a plain definition (confirm with `rg "__all__" scripts/shared/json_utils.py` before editing).

### Companion test files
- `tests/shared/test_json_utils.py`
  - Procedure: add `TestParseHttpJsonValue` (new) after `TestParseHttpJson` (line 1052) with cases for an object body, a list body, a scalar body, invalid JSON (`pytest.raises(ValueError, match="Invalid JSON")`), and that `parse_http_json` still rejects a list body.
  - Validation: `uv run pytest tests/shared/test_json_utils.py -q`.

## Compatibility considerations
- Additive: no existing signature or behavior changes; `parse_http_json` callers are unaffected.

## Security considerations
N/A: no new input source; the function decodes the same bytes `parse_http_json` already decodes.

## Rollback considerations
N/A: revert the commit; no persisted state.

## Validation plan
- `uv run pytest tests/shared/test_json_utils.py -q`
- `uv run ruff check scripts/shared/json_utils.py tests/shared/test_json_utils.py` and `uv run mypy scripts/shared/json_utils.py`
- `uv run lint-imports` (10 contracts kept)

## Completion criteria
- `parse_http_json_value` (new) returns the decoded value for object, list, and scalar bodies and raises `ValueError` for invalid JSON (AC-1).
- `parse_http_json` is byte-identical to before.
- The tests, ruff, mypy, and lint-imports pass.

## Out of Scope
- Any consumer change (procedures 05, 07, 09, 11); the shape normalizer (procedure 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-173728 | 20261221-173728 | Files: scripts/shared/json_utils.py, tests/shared/test_json_utils.py. Stale check clean (Step 2). |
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
- **Requirement ID**: `REQ-001` (decode helper returning any JSON value)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `scripts/shared/json_utils.py`, `tests/shared/test_json_utils.py`
