## Goal

Let rerank validation failures propagate as `RagRerankError` through `cross_encoder_rerank` by
removing the returned-`None` branch that silently degrades a failed parse (REQ-001, AC-1).

## Scope
**Release unit**: rerank validation contract with its docs and tests

## Assumptions

- `_apply_rerank_scores` (plan row 2) raises instead of returning `None`; this row removes the caller's
  `None` handling, so the only remaining fallback is the `RerankStage` RRF path.
- `test_run_rerank_fallback_on_rerank_error` (`tests/rag/test_rag_stages.py:1144-1155`) mocks the LLM and
  injects `RagRerankError`, so it stays green: the stage's fallback path is unchanged.

## Design decisions

- D1 keeps validation inside the parse function; this row only removes the swallowing branch
  (`scripts/rag/llm_client.py:204-205`) so the exception reaches the stage.
- No new exception class and no change to the stage's `RagRerankError` catch.

## Alternatives considered

- Return an empty list on invalid scores: rejected, an empty result still promotes an unevaluated
  candidate ordering and keeps the silent-degradation behavior the issue reports.

## Implementation

### Target file
`scripts/rag/llm_client.py`

### Procedure

Delete the `if result is None: raise RagRerankError("Cross-encoder rerank: score parse returned no
result")` branch (`scripts/rag/llm_client.py:204-205`), which exists only because
`_apply_rerank_scores` could return `None`; the function returns the validated ranked list directly. The
`RagRerankError` conversion for the LLM call itself (`:201-202`) stays unchanged.

### Method

Straight-line error propagation: `RagRerankError` from `scripts/rag/llm_prompts.py` is allowed to
propagate; the `httpx` and JSON-decode paths already raise `RagRerankError`.

### Details

- Keep the module's public signature unchanged (`cross_encoder_rerank` remains async and returns
  `list[RagHit]`); the return-type comment/docstring must no longer describe `None`.
- Do not add a `try/except` here; the boundary conversion to the canonical stage result is handled by
  the rerank stage's catch (`scripts/rag/stages/rerank.py:64-69`, `RagRerankError` at `:66`) and the
  service-boundary error conversion established by
  `plans/done/20261206-201136_ragrem004_rag-pipeline-outcomes.md`.

## Compatibility considerations

- Consumers: `scripts/rag/stages/rerank.py`, `scripts/rag/pipeline_refiner.py`, the MCP server
  (`scripts/mcp_servers/rag_pipeline/`). Callers that checked for `None` this cycle: none outside this
  function's own docstring, so no call-site update is needed.
- Tests: `tests/rag/test_rag_stages.py:1144-1155` (fallback through the mocked parse) and
  `tests/rag/test_rag_pipeline_stage.py:303-315` stay green; the new rejection-class tests are in
  plan row 6 and assert propagation through this function.
- Documentation: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (plan row 12).

## Security considerations

- The propagated error carries the rejection category and candidate ids, not candidate text (AC-3).

## Rollback considerations

- Reverting this file alone restores a silent `None` return and makes plan row 6 fail. Roll back with
  the release unit.

## Validation plan

- `uv run pytest tests/rag/test_rerank_validation.py` (asserts `RagRerankError` propagation).
- `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py`.
- Gates for this path per `rules/toolchain.md`.

## Completion criteria

- No branch of `cross_encoder_rerank` returns a value for an invalid response.
- Mutation check: restoring the `None` branch must fail `tests/rag/test_rerank_validation.py` (AC-1).

## Out of Scope

- The `get_embedding` response contract in the same file (def at `scripts/rag/llm_client.py:277`
  post-execution, `:279` pre-execution; the
  paragraph at `:298-309`) is plan row 6's territory in
  `plans/20261207-065349_ragrem009_rag-embedding-validation.md` and is not touched here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 1, table row 3. The unreachable `result is None` branch was deleted; the `RagRerankError` conversion for the LLM call itself is unchanged. Files: scripts/rag/llm_client.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-110211 | 20261209-110211 | Tests are plan row 6; propagation asserted in tests/rag/test_rerank_validation.py. The fallback pins at tests/rag/test_rag_stages.py:1144-1155 and tests/rag/test_rag_pipeline_stage.py stayed green. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | gates clean on this path. End-of-batch full suite recorded on the plan row 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan row 12, applied by procedure 12; `get_embedding` wording left to the open embedding plan as recorded in Out of scope. |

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
- **Requirement ID**: `REQ-001` (all-or-nothing rerank response validation, no per-candidate default)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `scripts/rag/llm_client.py`
