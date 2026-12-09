## Goal

Create the unit tests that exercise each rerank rejection class and the ordering-regression case for a
valid complete response (REQ-001, REQ-006, AC-1, AC-4).

## Scope
**Release unit**: rerank validation contract with its docs and tests

## Assumptions

- The test file does not exist yet; it is created by this row (`(new)`).
- Tests call `_apply_rerank_scores` directly through `scripts/rag/llm_prompts.py` and through
  `scripts/rag/llm_client.py`, so the propagation path from plan row 3 is covered by its own cases, not
  by the stage-level mocks.
- The rejection classes named by the plan row are: duplicate, missing, unknown, and out-of-range ids;
  boolean, string, null, NaN, and Infinity values; scores outside 0 to 10; partial responses.

## Design decisions

- Each rejection class gets one test that asserts `RagRerankError` is raised, so the contract is pinned at
  the unit level rather than through a mocked LLM.
- One ordering-regression test per valid complete map, comparing against the current sorted order, so the
  change is provably behavior-preserving for valid input (AC-1).

## Alternatives considered

- Extend `tests/rag/test_rag_stages.py` instead of creating a new file: rejected, the existing tests there
  go through a mocked parse function and cannot pin the validation rules themselves.

## Implementation

### Target file
`tests/rag/test_rerank_validation.py` (new)

### Procedure

Add per-rejection-class tests and ordering-regression tests as listed in the plan row; no production code
is changed by this document.

### Method

Direct function tests with plain fixtures: build a `candidates` list of `RagHit` and a raw JSON string,
call `_apply_rerank_scores`, and assert the exception or the order.

### Details

- One test per class: duplicate id, missing id, unknown id, out-of-range id, boolean, string, null,
  NaN, Infinity, score below 0, score above 10, empty/partial score map.
- Ordering regression: a valid map for 3 candidates, asserting the sorted order matches the expected
  order and that `top_k` truncation is unchanged.
- Assert the exception message names the rejection category and candidate id and contains no candidate
  content (AC-3).

## Compatibility considerations

- Imports only `scripts/rag/llm_prompts.py`, `scripts/rag/llm_client.py`, `scripts/rag/exceptions.py`,
  and the `RagHit`/`RankedHit` types; no fixture shared with other test modules.
- No existing test is modified by this document.

## Security considerations

- The tests are the enforcement point for AC-1: they must not accept a response in which some candidate
  was defaulted rather than scored.

## Rollback considerations

- Test-only; deleting this file removes the coverage of the validation contract and drops changed-line
  coverage below the `rules/toolchain.md` section 7 threshold.

## Validation plan

- `uv run pytest tests/rag/test_rerank_validation.py`.
- Mutation check: remove the validation loop in `scripts/rag/llm_prompts.py` and confirm at least one
  case fails (AC-1); restore the default score and confirm the missing-id case fails.
- Gates for this path per `rules/toolchain.md`.

## Completion criteria

- Every rejection class named by the plan row has a failing-response test, and the ordering-regression
  test shows valid responses keep their current order.

## Out of Scope

- Stage-level fallback behavior (`scripts/rag/stages/rerank.py`), already pinned by
  `tests/rag/test_rag_stages.py:1144-1155`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test module and the per-rejection-class tests | Completed | 20261209-110211 | 20261209-110211 | Plan step 3, table row 6. File created with the per-rejection-class cases (duplicate, missing, unknown, out-of-range ids; boolean, string, null; scores outside 0 to 10; malformed and partial responses). NaN and Infinity are covered by the malformed-response case because orjson rejects them at parse time, as recorded in the verification findings. |
| 2 | Add the ordering-regression test and the message-content assertion | Completed | 20261209-110211 | 20261209-110211 | Ordering-regression cases and the message-content assertion added; the message carries the rejection class and candidate id and never candidate content. 17 cases pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | Mutation checks caught: removing the validation loop and restoring the default score each fail at least one case. Gates clean; end-of-batch full suite recorded on the plan row 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: test-only row. |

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
- **Requirement ID**: `REQ-001` (all-or-nothing rerank response validation, no per-candidate default); `REQ-006` (tests cover each rejection class)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `tests/rag/test_rerank_validation.py`
