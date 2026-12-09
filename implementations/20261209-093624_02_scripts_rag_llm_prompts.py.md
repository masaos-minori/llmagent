## Goal

Make `_apply_rerank_scores` validate the whole score map before ranking (all-or-nothing) and remove
`_DEFAULT_RERANK_SCORE`, so a partial or malformed response cannot promote an unevaluated candidate;
add the matching clause to the rerank prompt template.

## Scope
**Release unit**: rerank validation contract with its docs and tests

## Assumptions

- The candidate ids are `1..N` over `candidates` exactly, as the prompt template already states
  (`scripts/rag/llm_prompts.py:82-89`).
- An empty score map is a partial response (the model evaluated nothing) and is rejected.
- The enforced range 0 to 10 inclusive follows the configured template wording confirmed this cycle
  (`config/rag_pipeline_mcp_server.toml:102`), enforced as a code constant.

## Design decisions

- **D1**: validate the entire score map before sorting; reject duplicate, missing, unknown,
  out-of-range ids, booleans, strings, null, NaN, Infinity, and scores outside 0 to 10.
- **D2**: delete `_DEFAULT_RERANK_SCORE` (`scripts/rag/llm_prompts.py:92`); no partial-credit path.
- Raise the existing `RagRerankError`; no new exception class (`scripts/rag/exceptions.py`).

## Alternatives considered

- Reject at parse time in `scripts/rag/llm_client.py`: rejected, the candidate set is only known in
  the parse function.
- Keep the default for valid-but-partial maps and reject only invalid values: rejected by REQ-001.

## Implementation

### Target file
`scripts/rag/llm_prompts.py`

### Procedure

Replace the per-candidate defaulting loop in `_apply_rerank_scores` (`scripts/rag/llm_prompts.py:234-260`)
with whole-map validation followed by the existing sort, and delete the `_DEFAULT_RERANK_SCORE`
constant (`:92`). Add the no-instructions clause to `_REFINER_PROMPT_TEMPLATE` (`:82-89`).

### Method

- Validate `score_map` before building the ranked list: the key set must equal the string form of
  `range(1, len(candidates) + 1)` (no duplicate, missing, unknown, or out-of-range ids); every value is
  `int | float` and not `bool`, is finite (`math.isfinite`), and is within `0.0` to `10.0`.
- Any violation raises `RagRerankError` naming the rejection class (duplicate/missing/unknown id,
  non-numeric, non-finite, out-of-range), never the response text.
- Sort and build `RankedHit` only after validation passes, keeping the current
  `float(score_map[i])` ordering behavior for valid maps.

### Details

- Add `import math` (new) to this module for the finite check; `orjson` and `re` are already imported.
- Import `RagRerankError` (already available at `scripts/rag/exceptions.py`, same `rag` layer per the
  `skills/DESIGN.md` Import Layer Contract); the parse failure at `:226-233` becomes a raise so the
  caller's `None` check can be removed in plan row 3.
- Change the JSON decode failure branch (`scripts/rag/llm_prompts.py:226-233`) to raise
  `RagRerankError`; `_apply_rerank_scores` no longer returns `None`, so its return type becomes
  `list[RagHit]` and the docstring's "Returns None on parse failure" line is removed.
- Add the "score every candidate exactly once, no omissions or repeats" clause to the prompt template;
  do not change the existing output format line, which the prompt-content pins read
  (`tests/rag/test_augment_refiner.py:213-243`, companion of plan row 5).

## Compatibility considerations

- Consumers: `scripts/rag/llm_client.py` (`import at :50`, plan row 3). No test imports
  `_DEFAULT_RERANK_SCORE`; no test asserts the defaulting behavior this cycle, so removing it breaks
  nothing outside the new tests in plan row 6.
- `tests/rag/test_rag_pipeline.py` imports `_build_rerank_prompt` (plan row 7) and must stay green for
  valid complete maps — ordering-regression coverage is in plan row 6.
- Documentation: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` and
  `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (plan rows 11, 12).

## Security considerations

- Rejection messages must not include candidate document text (REQ-004, AC-3); use id and category
  names only.

## Rollback considerations

- Reverting this file re-introduces per-candidate defaulting and makes plan rows 3, 6 fail. Roll back
  with the release unit.

## Validation plan

- `uv run pytest tests/rag/test_rerank_validation.py` (plan row 6, per rejection class).
- `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py`
  for the unchanged fallback path.
- Gates for this path per `rules/toolchain.md`; the parse function's coverage gap must reach the
  `rules/toolchain.md` section 7 threshold.

## Completion criteria

- No code path in `_apply_rerank_scores` assigns a score the model did not state.
- Mutation check: removing the validation loop or restoring the default must fail
  `tests/rag/test_rerank_validation.py` (AC-1).

## Out of Scope

- The stage-level RRF fallback (`scripts/rag/stages/rerank.py:67-69`) and `RagRerankError` itself.
- Changing the configured prompt template in `config/rag_pipeline_mcp_server.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Plan step 1, table row 2 |
| 2 | Add or update tests per Validation plan | Pending | — | — | Tests are plan row 6 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 11, 12 |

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
- **Requirement ID**: `REQ-001` (all-or-nothing rerank response validation, no per-candidate default); `REQ-003` (prompt clause naming the all-or-nothing rule)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `scripts/rag/llm_prompts.py`
