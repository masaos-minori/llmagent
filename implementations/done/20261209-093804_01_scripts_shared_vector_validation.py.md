## Goal
Create the single shared helper that defines the embedding contract: element count, numeric element type rejecting `bool`, finiteness, and float32 range, plus the stored-BLOB form of the same rules.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- The helper lives in `shared/` because `db` must not import `rag` and `shared` is the leaf layer (`.importlinter`: `shared-is-leaf`, `db-only-uses-shared`); it imports only the standard library.
- The expected dimension is an optional argument: `floats_to_blob` is called with variable lengths (`tests/rag/test_rag_utils.py` packs 1 and 384 elements; `scripts/rag/repository.py:163` packs the query vector), so `None` skips only the count rule. This corrects the Plan's earlier wording that every caller supplies a dimension (Plan amended 20261209).
- Callers keep their own message wording (pinned verbatim at `tests/rag/test_rag_utils.py:40-100` and `tests/rag/test_rag_stages.py:341`, `:479`), so the helper returns a structured violation instead of raising.
- `math.isfinite` on an `int` too large for a float raises `OverflowError`; the helper maps it to the out-of-range fault, which is stricter than today's uncaught `OverflowError` and matches the ragvec001 intent.

## Design decisions
- Return `VectorViolation` (new) (fields `fault` (new), `index` (new), `type_name` (new), `value_repr` (new), expected and observed length) from `first_element_violation` (new) and `blob_violation` (new); the callers decide the exception type and wording (D1, D4).
- `blob_violation` (new) takes `check_finite` (new) (default true) so `validate_embedding_blob` can keep a length-only contract; `session_consistency` counts non-finite vectors separately from dimension mismatches and must not change.

## Alternatives considered
Raising from the helper with one message shape was rejected: it breaks the verbatim pins of two call sites. Putting the helper in `rag/utils.py` was rejected by the import contract (`db` cannot import `rag`).

## Implementation
### Target file
`scripts/shared/vector_validation.py` (new)
### Procedure
- Create `scripts/shared/vector_validation.py` (new) with the module docstring, `FLOAT32_MAX` (new) `= 3.4028234663852886e38` (the value now duplicated at `scripts/rag/utils.py:28` and `scripts/rag/llm_client.py:65`), `VectorFault` (new) with members `LENGTH` (new), `NOT_NUMERIC` (new), `NON_FINITE` (new), `OUT_OF_RANGE` (new), `NOT_BYTES` (new), and the frozen dataclass `VectorViolation` (new).
- Add `first_element_violation` (new): `(values: Sequence[object], expected_dims: int | None = None) -> VectorViolation | None`. Check the count first when `expected_dims` is given, then each element in order: reject `bool` and any non-`int`/`float` (including `str` and `None`) as `NOT_NUMERIC` (new), then non-finite as `NON_FINITE` (new), then `abs(v) > FLOAT32_MAX` as `OUT_OF_RANGE` (new); return the first violation only.
- Add `blob_violation` (new): `(blob: object, expected_dims: int, *, check_finite: bool = True) -> VectorViolation | None`. Non-bytes is `NOT_BYTES` (new); zero bytes, a length that is not a multiple of four, and a length different from `expected_dims * 4` are `LENGTH` (new) with the observed element count (`len // 4`, or 0); when `check_finite` (new), unpack `<{n}f` and report the first non-finite index as `NON_FINITE` (new).
### Method
- Pure functions, no I/O, no logging, no imports from `db`, `rag`, `agent`, or `mcp_servers`.
- A violation carries `value_repr` (new) only for a single offending element (the existing messages already show it); it never carries the vector or the BLOB.
### Details
- Wrap the finiteness and range tests in `try/except OverflowError` so a huge `int` yields `OUT_OF_RANGE` (new).
- Use `type(v).__name__` for `type_name` (new) so the `bool` case reads `got bool` in the caller's message.
- Add `__all__`. Keep every function under the radon B grade by giving each rule its own small private function.

## Compatibility considerations
No existing caller yet; rows 2-5 and 7 adopt it. The `FLOAT32_MAX` (new) duplicates in `rag/utils.py` and `rag/llm_client.py` are removed by their own rows only when they become unused.

## Security considerations
No vector contents in any violation; only one element repr, as the current messages do (REQ-007).

## Rollback considerations
Delete the new module and its test; no other file imports it until the later rows land.

## Validation plan
- `uv run pytest tests/shared/test_vector_validation.py`
- `uv run ruff format scripts/shared/vector_validation.py` then `uv run ruff check scripts/shared/vector_validation.py`; `uv run mypy scripts/shared/vector_validation.py`
- `uv run lint-imports` (10 contracts kept); `uv run radon cc -s scripts/shared/vector_validation.py`; `uv run bandit scripts/shared/vector_validation.py`

## Completion criteria
- The module exists, is stdlib-only, and `lint-imports` keeps all contracts.
- Every rejection class and the accepted case are covered by the row 10 test document.

## Out of Scope
Changing `QWEN3_EMBEDDING_DIMS` or importing it into `shared/`; any caller change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Tests: Covered by the row 10 document (`tests/shared/test_vector_validation.py`). | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 4 | Documentation: Documented by the row 23 document (`docs/40_shared/shared_01_overview.md`). | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-001 (one shared contract), REQ-008 (dimension injected, not imported)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/shared/vector_validation.py`
