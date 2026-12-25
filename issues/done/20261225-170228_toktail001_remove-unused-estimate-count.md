# Remove the unused estimating token counter

## Priority
Medium

## Summary
Delete `get_token_count()` and the helpers that only serve it from `scripts/shared/token_counter.py`, leaving the module with the fail-closed exact counters that production uses.

## Background
Budget decisions moved to `get_exact_token_count()` and `get_exact_request_token_count()`, which fail closed (ADR-021). Display estimates call `estimate_tokens()` in `shared/token_estimation.py` directly.

## Problem
`get_token_count()` has no production caller: `rg -n -w get_token_count scripts tools` returns only its definition and one docstring mention. `_WarnOnce` and `_warn_tokenize_unavailable()` are used only by it. The module docstring and the shared documentation still describe a fallback from `/tokenize` to an estimate that no production path performs.

## Reason for Change
An unused fail-open counter next to the fail-closed ones invites a future budget caller to pick the wrong one.

## Implementation Intent
Delete the function and its private helpers and rewrite the module docstring around the two exact counters. Keep the exact counters, `TokenizerUnavailableError`, and `shared/token_estimation.py` unchanged.

## Target Files or Areas
- `scripts/shared/token_counter.py`
- `tests/shared/test_token_counter.py`
- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` (token counter section)

## Required Changes
- Remove `get_token_count()`, `_WarnOnce`, and `_warn_tokenize_unavailable()`, plus the imports that become unused (including `estimate_tokens`).
- Remove the reference to `get_token_count()` in the `get_exact_token_count()` docstring and the display-path priority list in the module docstring.
- Delete the tests of the removed function. Keep the coverage of `_fetch_token_count()` response parsing by moving those cases onto `get_exact_token_count()`.
- Update the token counter section of the shared document to describe only the exact counters; state that estimates live in `shared/token_estimation.py`.

## Constraints
- No change to the behavior, signatures, or failure codes of the exact counters.

## Acceptance Criteria
- `rg -n -w 'get_token_count|_WarnOnce' scripts tests docs` returns no hit.
- Response-parsing cases (`n_tokens`, `tokens` list, neither, HTTP error) stay covered through the exact counter.
- `uv run pytest tests/shared/test_token_counter.py tests/agent`, ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run the focused tests above, then `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Required: the shared runtime document section for `token_counter`.

## Out of Scope
- `shared/token_estimation.py`, budget logic in `scripts/agent`, and configuration keys.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-run the zero-caller search before deleting. Do not add a replacement fallback.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170228
- **Related target files**: `scripts/shared/token_counter.py`, `tests/shared/test_token_counter.py`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` (token counter section)

## Verification (adversarial, 2026-12-25)
- Confirmed: `rg -n -w get_token_count` finds only the definition, one docstring and `tests/shared/test_token_counter.py`. `_WarnOnce`, `_warn_tokenize_unavailable()`, `estimate_tokens`, `logging` and `logger` are used only by it.
- The fail-closed control (`get_exact_token_count`, `get_exact_request_token_count`) is untouched.
