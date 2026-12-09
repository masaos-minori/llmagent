## Goal

Add the negative-`max_paraphrases` `ValueError` pin while keeping the zero-only pins green, so the clamp
removal in `scripts/rag/llm_prompts.py` is regression-locked on the negative path only (REQ-005 reject
invalid count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/rag/test_rag_stages.py`: add pins to `TestParseMqeResponseNormalization` for
  `max_paraphrases=-1` and `max_paraphrases=True` (a `bool`, which `isinstance(x, int)` accepts).
- Keep `test_max_paraphrases_truncates` (`:781-788`) and
  `test_max_paraphrases_zero_keeps_original_only` (`:795-800`) exactly as they are: zero stays valid.
- No `top_k` pin here: `tests/rag/test_rerank_validation.py` owns rerank behavior, and row 6's `top_k`
  guard is verified by that module staying green plus the new negative case recorded in row 6.

## Assumptions
- Row 6 (`scripts/rag/llm_prompts.py`) lands first.
- Frozen row 13 cites `test_rag_stages.py:775-788` and the Plan records `:783-788` as the zero-only pin;
  at HEAD `70d4833ce` the truncation pin is `:781-788` and the zero pin is `:795-800`, both in
  `TestParseMqeResponseNormalization`. Frozen rows are not rewritten (Plan Freeze).
- These tests import `_parse_mqe_response` inside each test body (`from rag.llm_prompts import ...`), the
  pattern the new pins copy; no module-level import change is needed.
- `tests/rag/` is not a test-taxonomy classified area (`tools/check_test_taxonomy.py:66-70` lists only
  `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no marker is required in this file.

## Design decisions
- Pin `-1` and `True` as two separate assertions inside one parametrized test: they are two different ways
  a caller reaches the same guard, and a `bool` slip would otherwise stay invisible because Python treats
  `True` as `1`.
- Assert `pytest.raises(ValueError, match="max_paraphrases")`: the contract being pinned is that the
  message names the argument (AC-005), not its wording.

## Alternatives considered
- Pin `max_paraphrases=None` as invalid — rejected: `None` is the documented uncapped case, already pinned
  by `test_legacy_call_unlimited` (`:806-811`), and row 6 keeps it valid.
- Add a `max_paraphrases` cap to `tests/rag/test_rerank_validation.py` — rejected: that module pins rerank
  score validation, not MQE counts.

## Implementation
### Target file
`tests/rag/test_rag_stages.py`
### Procedure
- Inside `TestParseMqeResponseNormalization`, add
  `@pytest.mark.parametrize("bad_value", [-1, True])` and one test that builds a normal two-paraphrase raw
  JSON payload and asserts `pytest.raises(ValueError, match="max_paraphrases")` from
  `_parse_mqe_response(raw, "original", max_paraphrases=bad_value)`.
- Do not modify the truncation, zero, or legacy-uncapped pins.
### Method
One parametrized test added; existing pins untouched.
### Details
- The raw payload should reuse the existing style: `raw = json.dumps({"paraphrases": ["a", "b"]})`.
- The parametrized id for `True` must be distinguishable from `-1` in the failure output, which the
  default ids provide.

## Compatibility considerations
- Test-only file; no production contract change.
- The zero-only semantics the Plan calls "unchanged" remain pinned, so a later attempt to reject `0` fails
  this module.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit together with row 6's guard.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/rag/test_rag_stages.py -k paraphrases` | negative and bool values raise; zero and truncation pins pass |
| Zero semantics preserved | `uv run pytest tests/rag/test_rag_stages.py -k zero_keeps_original` | green |
| Mutation check | restore `max(0, max_paraphrases)` in `scripts/rag/llm_prompts.py` locally, run the new pins, then revert | the new pins fail |
| Lint | `uv run ruff check tests/rag/test_rag_stages.py` | clean |

## Completion criteria
- The module fails if `max_paraphrases < 0` or a `bool` is silently clamped (AC-005).
- The zero-only pin and the uncapped-legacy pin still pass (Plan Assumptions).

## Out of Scope
- `scripts/rag/llm_prompts.py` (row 6).
- `tests/rag/test_rerank_validation.py` — read-only reference for the rerank pins.
- `scripts/shared/config_validator.py` — read-only reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the parametrized negative and bool pins | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-005 (reject invalid count parameters with a named-key `ValueError`)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/rag/test_rag_stages.py`
