## Goal
- Make the exact-tokenizer path fail closed when `tokenize_url` is empty or unreachable, and keep the category-aware estimate path display-only, so a budget decision never rests on an estimate (`REQ-003` tokenizer failure, `REQ-006` exact tokenizer, `REQ-010` aggregate-only / `AC-1`, `AC-3`, `AC-4`).

## Scope
**Release unit**: Contract and enforcement

- In scope: `scripts/shared/token_counter.py` only.

## Assumptions
- The maintainer decision of 2026-12-04 is that an empty or unreachable tokenizer is a fail-closed condition, not a fallback (plan Assumptions).
- `shared` is a leaf layer and must not import the agent layer, so the failure signal raised here is a `shared` exception, which the enforcement point (row 10) maps to the domain error defined by row 8.
- Percentages may still be shown from an estimate when the exact count is unavailable; the plan records that as an open confirmation (UNK-05), so any estimate-derived percentage must be labelled as an estimate by the display rows.

## Design decisions
- Keep `get_token_count()` as the display path, returning `(count, is_exact=False)` when the exact source is unavailable, so existing display behavior and its tests stay intact.
- Add `get_exact_token_count` (new) for the enforcement path: it returns only an exact count or raises `TokenizerUnavailableError` (new), covering an empty `tokenize_url`, an unreachable endpoint, and a zero or unusable response.
- `_WarnOnce` stays only on the display path; a fail-closed call must not be silenced by a warn-once flag (`scripts/shared/token_counter.py:41`).

## Alternatives considered
- Adding a `fail_closed` flag to `get_token_count()`: rejected, the two paths have different contracts — one may fall back for display, the other must not for a decision — and one function with a flag cannot express both return shapes.
- Defining the exception in `scripts/shared/llm_exceptions.py` next to `LLMTransportError`: rejected, `LLMTransportError` carries `partial_text`, a content field that must not be reused for an aggregate-only failure (REQ-010).

## Implementation
### Target file
`scripts/shared/token_counter.py`

### Procedure
1. Define `TokenizerUnavailableError` (new) with aggregate fields only (the reason code and the category count that triggered the decision); no message text is stored.
2. Add `get_exact_token_count` (new) that uses the existing `_fetch_token_count` helper (`scripts/shared/token_counter.py:110`) and raises `TokenizerUnavailableError` (new) for an empty `tokenize_url`, a transport error, or an unusable response.
3. Leave `get_token_count()` behavior unchanged for the display path, and note in the module docstring that the priority order now applies to display only, since the estimate is no longer a decision source.

### Method
- Add functions; do not change the ratios in `scripts/shared/token_estimation.py`, which stays the display estimator.

### Details
- Keep line length under 88 characters (`rules/coding.md`).
- The exception message names the reason code and the configured field path, never the request content that was being counted.

## Compatibility considerations
- Existing tests in `tests/shared/test_token_counter.py` assert the display path's fallback behavior (`:114`, `:152`, `:162`, `:173`, `:184`) and remain valid because that path is unchanged.
- The enforcement point (row 10) is the only new reader; the display rows (17, 21) keep calling the display function.

## Security considerations
- Aggregate-only fields (REQ-010): the failure signal cannot carry the serialized text that `_serialise_for_tokenize` builds for the request.

## Rollback considerations
- Revert the commit together with rows 7, 8, 9 and 10 (one release unit).

## Validation plan
- `uv run pytest tests/shared/test_token_counter.py` — the tokenizer failure tests for an empty `tokenize_url` and an unreachable endpoint (plan Tests, `REQ-003` / `AC-1`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- A budget decision that needs the exact count fails with `TokenizerUnavailableError` (new) when the endpoint is empty or unreachable, and no estimate is returned from the enforcement path.
- The display path still returns an estimate marked `is_exact=False`, and its existing tests pass unchanged.

## Out of Scope
- The mapping to the domain error (rows 8, 9, 10), the percentage labelling decision (UNK-05, display rows), the estimate ratios (`scripts/shared/token_estimation.py`), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define `TokenizerUnavailableError` (new) with aggregate-only fields | Completed | 20261204-132212 | 20261204-132212 | RuntimeError subclass in scripts/shared/token_counter.py with reason, field path and category count only; message built from those three values. Field path is the module constant TOKENIZE_URL_FIELD_PATH; the reason code is supplied by the caller so the leaf module does not name agent-layer codes. |
| 2 | Add `get_exact_token_count` (new) for the enforcement path | Completed | 20261204-132212 | 20261204-132212 | get_exact_token_count added over the existing _fetch_token_count helper; empty URL, transport error, and zero or unusable response all raise. _WarnOnce stays on the display path only. Module docstring now states the priority order applies to display only. |
| 3 | Add the failure cases in `tests/shared/test_token_counter.py` (empty URL, unreachable endpoint, unusable response) | Completed | 20261204-132212 | 20261204-132212 | 7 cases added to tests/shared/test_token_counter.py: empty URL, unreachable endpoint, status error, unusable response, exact value, aggregate-only field set and message, display path still falls back. Targeted run 35 passed. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-132212 | — | Fast gates pass (module size, docs policy, stale references, mock patch targets, reference table, docstrings, taxonomy); mypy 692 files, lint-imports 10 kept, bandit clean on the file. Full suite deferred to the end of the release unit. Deviation: executed before procedure 10, which calls this function, so the seq order was swapped for this pair. Release-unit close numbers: full suite 18065 passed, 6 skipped, 1 flaky failure outside this plan (tests/mcp_servers/test_mcp_dispatch_concurrency.py TestLeaseHeartbeat test_lease_renewed_while_the_handler_runs, passes on isolated and module re-run), diff coverage 100 percent over 319 diff lines against the 90 percent threshold. Fast gates pass on the target files. |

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
- **Requirement ID**: `REQ-003` (tokenizer failure), `REQ-006` (exact tokenizer, estimate display-only), `REQ-010` (aggregate-only count source) / `AC-1`, `AC-3`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/shared/token_counter.py`
