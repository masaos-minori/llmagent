# Truncated non-string health details lose the ellipsis and the unknown-status fallback is duplicated

## Priority
Low

## Summary
Fix detail truncation in `scripts/agent/shared/health_models.py` and build the unknown-status interpretation in one place.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
`summarize_details()` slices `str(extra)` to the limit before `_truncate()`, so a non-string payload is cut without the ellipsis that a string payload gets. `interpret_health_body()` builds the same unknown-status `HealthInterpretation` twice.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Pass the full string to `_truncate()`. Add one private constructor for the unknown interpretation, taking the optional parse failure reason.

## Target Files or Areas
- `scripts/agent/shared/health_models.py`
- `tests/agent/shared/test_mcp_health_interpretation.py`

## Required Changes
- Remove the pre-slice in `summarize_details()`.
- Share the unknown-status construction between the empty-body and parse-failure paths.
- Add a test for a long non-string detail.

## Constraints
- Field values of both fallback paths must not change.

## Acceptance Criteria
- A long dict detail ends with the ellipsis and has the same length limit as a long string detail.
- Existing interpretation tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
Unit test for the long non-string detail; `tests/agent/shared/` and `tests/agent/commands/test_cmd_mcp.py`.

## Documentation Impact
Not required: no document states the truncation form.

## Out of Scope
- `McpHealthProbeResult` and startup validation DTOs.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191427
- **Related target files**: `scripts/agent/shared/health_models.py`, `tests/agent/shared/test_mcp_health_interpretation.py`
