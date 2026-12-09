## Goal

Make negative count arguments fail loudly in `scripts/rag/llm_prompts.py` — `max_paraphrases < 0` and
`top_k < 1` raise a named-key `ValueError` — instead of silently clamping or slicing from the end, and
align the docstrings with that rule (REQ-005 reject invalid count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- `_normalize_paraphrases()` (`scripts/rag/llm_prompts.py:134-148`): replace the silent
  `limit = None if max_paraphrases is None else max(0, max_paraphrases)` clamp with explicit validation.
- `_parse_mqe_response()` (`:165-192`): validate `max_paraphrases` at the entry point (`None` and `0`
  stay valid; a negative or non-int value raises).
- `_apply_rerank_scores()` (`:213-278`): validate `top_k` before `scored[:top_k]` at `:278`.
- Docstring wording at `:143-144` ("a limit of zero or below keeps none") and at `:217-227`.

## Assumptions
- The real defect for `top_k` is the negative path, not zero: `scored[:0]` yields an empty list (not an
  unbounded slice as the frozen row's wording suggests), while `scored[:-1]` silently drops the last
  ranked candidate. Verified at HEAD `70d4833ce` (`:278`).
- `scripts/shared/config_validator.py:31-40 _INT_MINIMUMS` already enforces `>= 1` for `top_k_search`,
  `top_k_rerank`, `rag_top_k`, `mqe_n_queries`, and `max_chunks_per_doc`, so a negative value can only
  reach these functions through a direct call, not through configuration.
- Production callers: `scripts/rag/llm_client.py:158-159` passes `cfg.mqe_n_queries` and `:200` passes
  `top_k`, both config-validated.
- Zero-only semantics are already pinned at `tests/rag/test_rag_stages.py:795-800` and must stay green.

## Design decisions
- Reject at the public entry (`_parse_mqe_response`, `_apply_rerank_scores`) rather than inside the
  private normalizer, so the raise names the argument the caller actually supplied.
- Follow the repository's existing raise shape: `scripts/rag/repository.py:142-147` rejects `top_k` with
  `Invalid top_k: {top_k}. Must be an integer greater than zero.` and treats `bool` as invalid;
  `scripts/mcp_servers/tool_validators.py:105-107` uses the `{tool}: {field} must ...` form. Messages here
  name the key (`max_paraphrases`, `top_k`) and reject `bool` explicitly, because `isinstance(True, int)`
  is true.

## Alternatives considered
- Keep `max(0, ...)` and only document the clamp — rejected: REQ-005 lists the silent clamp as the drift.
- Raise `TypeError` for non-integers — rejected: `repository._validate_top_k` raises `ValueError` for the
  same class of bad value, and one exception type keeps the boundary contract uniform.

## Implementation
### Target file
`scripts/rag/llm_prompts.py`
### Procedure
- Add a `max_paraphrases` validation step in `_parse_mqe_response()` before `_normalize_paraphrases()` is
  called, then simplify the normalizer's `limit` computation to `None if max_paraphrases is None else max_paraphrases`.
- Add a `top_k` validation step at the top of `_apply_rerank_scores()`, before any parsing work, so an
  invalid count fails before an LLM-output parse.
- Update the two docstrings to state the accepted ranges.
### Method
Two guard blocks plus docstring text; no change to the happy-path selection logic.
### Details
- `_normalize_paraphrases()` keeps its dedup/casefold semantics untouched (`:146-160`).
- The `top_k` guard must run before the `re.search` at `:228` so an invalid count never consumes parse
  work or logs the `logger.info` at `:277`.

## Compatibility considerations
- Behavior flip for invalid inputs only: a caller that previously got a clamped or short-by-one list now
  receives `ValueError`. The consumer scan found only test pins; production callers pass
  config-validated values (Assumptions).
- No persisted schema, tool schema, or config change.

## Security considerations
N/A: numeric argument validation only; no path, credential, or network handling involved.

## Rollback considerations
N/A: revert the commit. If a runtime caller is discovered that relied on the clamp, revert and record it
in the Plan's Blocker Log before retrying.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Negative pins | `uv run pytest tests/rag/test_rag_stages.py -k paraphrase` | negative `max_paraphrases` raises, zero pin stays green (row 13) |
| Zero semantics preserved | `uv run pytest tests/rag/test_rag_stages.py -k max_paraphrases` | `:795-800` unchanged |
| Rerank pins | `uv run pytest tests/rag/test_rerank_validation.py` | existing all-or-nothing pins stay green |
| Lint/type | `uv run ruff check scripts/rag/llm_prompts.py`; `uv run mypy scripts/rag/llm_prompts.py` | clean |

## Completion criteria
- `_apply_rerank_scores(top_k=-1)` raises a named-key `ValueError` and cannot return N-1 candidates
  (AC-005).
- `_parse_mqe_response(max_paraphrases=-1)` raises; `max_paraphrases=0` still returns the original query
  only (AC-005, Plan Assumptions).
- No docstring in this module describes a clamp for a negative value (AC-001).

## Out of Scope
- `tests/rag/test_rag_stages.py` additions (row 13).
- `scripts/rag/llm_client.py` and `scripts/shared/config_validator.py` — read-only references.
- `max_chunks_per_doc`: `scripts/rag/repository.py` `deduplicate_chunks` behavior is not a frozen row of
  this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `max_paraphrases` guard and drop the clamp | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Add the `top_k` guard before parse work | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Align both docstrings | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 4 | Add or update tests per Validation plan | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Related target files**: `scripts/rag/llm_prompts.py`
