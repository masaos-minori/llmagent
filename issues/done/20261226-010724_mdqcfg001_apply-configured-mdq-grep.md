# Apply configured mdq grep and outline defaults

## Priority
Low

## Summary
Four mdq configuration values are never applied because the request models supply their own non-null defaults.

## Background
`MdqService.grep_docs()` and `outline()` fall back to the configuration only when the request field is absent (`None`).

## Problem
`Explicit in code`: `GrepDocsRequest` defaults `max_chars_per_match=500`, `context_before=2`, `context_after=2`, and `OutlineRequest` defaults `max_depth=6`. A call that omits them therefore uses these literals, not the configured `max_chars_per_match`, `context_before`, `context_after`, or `max_outline_depth`. A request can also raise `max_chars_per_match` above a lower configured value.

Reproduced on 2026-12-26 with `max_chars_per_match=10`, `context_before=0`, `context_after=0`, `max_outline_depth=1`: `grep_docs` returned context lines and `outline` returned a level-3 heading.

## Reason for Change
An operator who narrows these values gets no effect and no error. The shipped values equal the literals, which hides it.

## Implementation Intent
Make the request defaults `None` so the configured value applies, and bound a request value by the configured cap where the field is a cap.

## Target Files or Areas
- `scripts/mcp_servers/mdq/mdq_models.py`
- `scripts/mcp_servers/mdq/mdq_service.py`
- `tests/mcp_servers/mdq/`

## Required Changes
- Add failing tests with configured values that differ from the literals.
- Default the four fields to `None` and update their published descriptions.
- Take the minimum of request and configuration for `max_chars_per_match` and `max_depth`.

## Constraints
An explicit `0` for context lines must stay `0`.

## Acceptance Criteria
- A call that omits a field uses the configured value.
- A request cannot exceed the configured `max_chars_per_match` or `max_outline_depth`.

## Testing Expectations
`uv run pytest tests/mcp_servers/mdq`, ruff, mypy.

## Documentation Impact
`config/mdq_mcp_server.toml` comments already describe the intended behavior; check `docs/22_mcp/mcp_04_04_mdq.md`.

## Out of Scope
Changing the shipped values.

## Dependencies
N/A: none

## Unresolved Questions
`Needs confirmation`: whether `max_depth` is meant as a cap or only as a default.

## AI Implementation Instruction
Keep the published schema generated from the models.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010724
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/`
