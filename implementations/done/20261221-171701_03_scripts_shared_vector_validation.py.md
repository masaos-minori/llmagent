## Goal
Add the one shape normalizer that turns a decoded embed response into the flat candidate vector, or `None` when the shape is unrecognized (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/shared/vector_validation.py` and its companion test file change.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- Live shape observed 2026-12-21: `[{"index": 0, "embedding": [[<1024 floats>]]}]`; the documented shape is `{"embedding": [...]}`. Both must be accepted (Plan D3).

## Design decisions
- `embedding_from_payload` (new) follows the module style: it returns `None` instead of raising, so each caller keeps its own exception type and message.
- It only unwraps the wrapper; element and length checks stay in `first_element_violation`, so a nested vector that slips through would still fail there.

## Alternatives considered
- Placing it in `shared/llm_client.py` or a new module: rejected in the Plan (Design D1).
- Returning a violation object with a reason: rejected, every caller maps `None` to one existing message.

## Implementation
### Target file
`scripts/shared/vector_validation.py`

### Procedure
1. Add `embedding_from_payload` (new) before `first_element_violation` or after `blob_violation` (module has no ordering rule; keep it above the element checks).
2. Add `"embedding_from_payload"` to `__all__` (lines 25-31), keeping the list sorted as it is now (constants first, classes, then functions alphabetically).
3. Update the module docstring's rule list with one line: the response wrapper (the object shape and the one-object-list shape with a flat or singly nested vector) is unwrapped here.

### Method
- Signature: `def embedding_from_payload(payload: object) -> list[Any] | None` (corrected during implementation: `list[object]` fails mypy at the three consumers that return the vector as `list[float]`; `Any` matches the old untyped `dict.get` result).
- Rule D3: (a) if `payload` is a `list`, require `len == 1` and `payload[0]` a `dict`, else return `None`, then use that object; (b) if `payload` is a `dict`, use it; otherwise `None`. (c) `embedding = obj.get("embedding")`; not a `list` or empty returns `None`. (d) If `embedding[0]` is a `list`: require `len(embedding) == 1` and a non-empty inner list, return the inner list; else `None`. (e) Otherwise return `embedding` unchanged (the flat vector).

### Details
- Docstring states it applies to the embed endpoint response only (Plan Risk).
- Never include vector contents in any value it returns beyond the list itself; no logging here.
- Rejected shapes pinned by the tests: empty list, two objects, list of non-dict, two inner vectors, empty inner vector, missing key, non-list `embedding`, empty `embedding`, scalar or string payload, `None`.

### Companion test files
- `tests/shared/test_vector_validation.py`
  - Procedure: add `TestEmbeddingFromPayload` (new) with parametrized accepted cases (`{"embedding": [1.0, 2.0]}`, `{"embedding": [[1.0, 2.0]]}`, `[{"embedding": [1.0, 2.0]}]`, `[{"index": 0, "embedding": [[1.0, 2.0]]}]`, each returning `[1.0, 2.0]`) and the rejected cases listed in Details, each returning `None`; import `embedding_from_payload` (new) in the existing import block.
  - Validation: `uv run pytest tests/shared/test_vector_validation.py -q`.

## Compatibility considerations
- Additive export; the seven importing modules and `first_element_violation` / `blob_violation` are unchanged.

## Security considerations
- The function accepts only list and dict shapes and never evaluates content; an unrecognized payload yields `None` and a caller-side failure, so a malformed reply is not silently accepted.

## Rollback considerations
N/A: revert the commit; no persisted state.

## Validation plan
- `uv run pytest tests/shared/test_vector_validation.py -q`
- `uv run ruff check scripts/shared/vector_validation.py tests/shared/test_vector_validation.py` and `uv run mypy scripts/shared/vector_validation.py`
- `uv run lint-imports` (the module must import only the standard library)

## Completion criteria
- Both accepted shapes return the flat vector and every listed rejected shape returns `None` (AC-2, AC-3).
- `__all__` exports the function; lint, types, and the import contracts pass.

## Out of Scope
- Element or length validation changes; any consumer change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-173728 | 20261221-173728 | Files: scripts/shared/vector_validation.py, tests/shared/test_vector_validation.py. Stale check clean (Step 2). |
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
- **Requirement ID**: `REQ-002` (shape normalizer for the embed response)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `scripts/shared/vector_validation.py`, `tests/shared/test_vector_validation.py`
