## Goal

Add the refined-path success test that asserts the wrapped outer structure, leaving the fallback-reason
pins unchanged (REQ-002, REQ-006, AC-2, AC-4).

## Scope
**Release unit**: Refiner output boundary with the detection shape

## Assumptions

- The existing fallback pins at `tests/rag/test_pipeline_refiner_fallback.py:32-69` cover reasons only and
  stay unchanged; this row adds one success-shape test.
- The test calls `run_refiner` with a mocked LLM that returns a string containing a boundary marker, so it
  observes the wrapped output from `scripts/rag/pipeline_refiner.py` (plan row 5).

## Design decisions

- Assert the outer structure at the wrapper level rather than at the LLM layer, consistent with D3.
- Use the marker constants imported from `scripts/rag/utils.py` in the assertion, so the test tracks the
  single definition of the markers.

## Alternatives considered

- Assert only that the output starts with the start marker: rejected, AC-2 requires showing that an
  embedded marker cannot close the boundary.

## Implementation

### Target file
`tests/rag/test_pipeline_refiner_fallback.py`

### Procedure

Add one success test: mocked LLM output containing an inner `[RAG_CONTEXT_END]`, expected result is the
sanitized text wrapped in `RAG_BLOCK_START` and `RAG_BLOCK_END`, with `reason` `None`.

### Method

Constructor-injection fixture matching the file's existing style; assert the outer block, the absence of a
second start marker, and the single trailing end marker.

### Details

- Also assert the log line emits category names and counts and no document text, which is the AC-3 pin for
  this boundary (captured with `capsys` or the module logger, matching the file's existing logging checks).
- Do not change the existing fallback tests.

## Compatibility considerations

- Depends on plan row 5 (`scripts/rag/pipeline_refiner.py`) landing in the same release unit.
- No other test module reads `RefineResult` shape.

## Security considerations

- This is the test that demonstrates the trust boundary cannot be closed from inside untrusted content
  (AC-2).

## Rollback considerations

- Test-only; reverting it removes the only observable check of the refined-path shape. Roll back with the
  release unit.

## Validation plan

- `uv run pytest tests/rag/test_pipeline_refiner_fallback.py`.
- Mutation check: remove the wrap in `scripts/rag/pipeline_refiner.py` and confirm the new test fails while
  the fallback pins stay green.
- Gates for this path per `rules/toolchain.md`.

## Completion criteria

- The success test shows the refined path produces the same outer structure as the raw path, and the
  fallback pins are unchanged.

## Out of Scope

- Prompt-content assertions, which are in `tests/rag/test_augment_refiner.py` (plan row 9, companion of
  plan row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Plan step 3, table row 10 |
| 2 | Add or update tests per Validation plan | Pending | — | — | This document's target is the test file itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | N/A: test-only row |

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
- **Requirement ID**: `REQ-002` (Refiner output wrapped in the canonical context block, embedded markers neutralized); `REQ-006` (tests cover each rejection class)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback.py`
