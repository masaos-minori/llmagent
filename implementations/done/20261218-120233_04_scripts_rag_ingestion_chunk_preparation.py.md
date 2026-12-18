## Goal

Delete the `hasattr` test and the unreachable "unexpected result type" `else` in `scripts/rag/ingestion/chunk_preparation.py`, letting the union be exhausted by its type (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold inside `ChunkFactory.prepare`: `result = future.result()` at `:52`; `if isinstance(result, PreparedChunk):` at `:53` with its appends at `:54-55`; `elif isinstance(result, IngestionFailureReason):` at `:56`; `reason_str = (result.value if hasattr(result, "value") else str(result))` at `:57-59`; the `embed_failed` increment gated on `result is IngestionFailureReason.EMBEDDING_FAILED` at `:60-61`; `failed_paths.append((path, reason_str))` at `:62`; the unreachable `else` with the `unexpected result type` string at `:63-65`; the `except (httpx.HTTPStatusError, httpx.RequestError, OSError, ValueError, ...)` clause follows. File is 3615 B.
- The union the futures return is `PreparedChunk | IngestionFailureReason` (`IngestionFailureReason` is a `StrEnum` at `scripts/rag/enums.py:40`), so after the `PreparedChunk` test the `else` is already narrowed to `IngestionFailureReason` by mypy: `hasattr` is always true and the `else` branch can never run. No test patches `_embed_and_store` to a non-union value (plan Background, re-confirmed 20261218 — `tests/rag/ingestion/test_rag_ingester.py:372-377` only mocks `prepare`'s whole return, it does not exercise this branch).
- Landing order: this file is not one of the three modules the ingestrev001 dependency names (that batch's phase 2 edits `chunk_grouping.py`, `file_routing.py` and `embedding.py`); the ingestrev005 batch `20261218-111732` cites this file's `embed_failed` increment as reference context; any landing order, re-anchor by branch text.

## Design decisions
- The failure branch becomes the `else` of the `PreparedChunk` test (REQ-004): `reason_str = result.value` replaces the `hasattr` ternary — `result.value` is the enum's string value (`"embedding_failed"`, `"parse_failed"`, ...), already what the routing and tests compare against (plan UNK-03 recommendation taken: no runtime guard; a future producer returning something else fails `mypy`).
- Delete the `elif isinstance(result, IngestionFailureReason):` header together with the `else` body: two branches collapse into one; the `unexpected result type` string leaves the rejection vocabulary (plan Problem: no run can produce it).
- The `embed_failed` increment keeps its exact condition (`result is IngestionFailureReason.EMBEDDING_FAILED`) — counting semantics unchanged (plan REQ-004).

## Alternatives considered
- Keeping `str(result)` as a belt-and-braces fallback: rejected — a `StrEnum` renders identically, and keeping the ternary keeps the second statement of a rule the type system owns (plan Problem, second bullet).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_preparation.py`

### Procedure
- Replace `:56-65` with the single `else` branch per Design decisions: `reason_str = result.value`, the unchanged `embed_failed` increment, `failed_paths.append((path, reason_str))`.
- Do not touch the `except (...)` clause, the `as_completed` loop, or the `PreparedChunk` branch.

### Method
- Plan Phase 2, fourth module; run `uv run mypy scripts` and `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q` after.

### Details
- mypy must narrow `result` to `IngestionFailureReason` in the new `else` for `.value` to type-check (AC-8: no new `isinstance` narrowing may be introduced; if mypy demands narrowing the implementer stops and reports per plan Risks).

## Compatibility considerations
- `tests/rag/ingestion/test_rag_ingester.py` passes unmodified (its `prepare` fixtures mock the whole return tuple).
- `vulture` reports no new name; the removed string literal is not a name.

## Security considerations
N/A: unreachable-branch deletion; failure routing tuples unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_preparation.py` | reason-string pinning test (seq 05) plus pipeline tests | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q` | Green; new test passes before and after (AC-5) |
| Readback | dead code gone | `rg -n "hasattr\(" scripts/rag/ingestion`; `rg -n "unexpected result type" scripts/rag/ingestion` | No hits (AC-1) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check` | Green, no new narrowing (AC-8) |

## Completion criteria
- The failure branch is the narrowed `else` using `result.value`, the `hasattr` test and the `unexpected result type` branch are gone, and `embed_failed` still counts only `embedding_failed` (AC-1, AC-5).

## Out of Scope
- The reason-string test itself (owned by seq 05); the `except (...)` clause; `ChunkFactory._embed_and_store` and its shim (ingestrev012); the embedding-level mapping (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-122647 | 20261218-122647 | Files: scripts/rag/ingestion/chunk_preparation.py; stale check clean; 3a: anchors verified |
| 2 | N/A: test owner is seq 05 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-122647 | 20261218-122647 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06 |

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
- **Requirement ID**: `REQ-004` (union exhausted by its type; unreachable branch deleted)
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120233
- **Related target files**: `scripts/rag/ingestion/chunk_preparation.py`
