# Authorize mdq paths before testing their existence

## Priority
Medium

## Summary
mdq tests whether a path exists before it authorizes it, so a caller can tell whether a file outside allowed_dirs exists.

## Background
`authorize_path()` resolves with `strict=False`, so it can judge a missing path.

## Problem
`Explicit in code`, reproduced on 2026-12-26: for a path outside `allowed_dirs`, `outline` answers `not_found` for an absent file and `authorization_error` for an existing one; `index_paths` and `refresh_index` (executed and dry run) complete with a skipped path for an absent file and are denied for an existing one.

## Reason for Change
It is a file-existence oracle for any path the mdq process can stat.

## Implementation Intent
Authorize first; test existence only for an authorized path.

## Target Files or Areas
- `scripts/mcp_servers/mdq/index_decision.py`
- `scripts/mcp_servers/mdq/mdq_service.py`
- `tests/mcp_servers/mdq/test_mdq_path_jail.py`

## Required Changes
- Add failing tests first.
- Reorder the checks in `outline`, `_validated_indexable_path()`, and `_validate_paths()`.

## Constraints
Authorization stays fail-closed. A missing path inside the allowed roots keeps its current answer.

## Acceptance Criteria
- A path outside the roots is answered identically whether or not it exists.

## Testing Expectations
`uv run pytest tests/mcp_servers/mdq`, ruff, mypy.

## Documentation Impact
Path Control in `docs/22_mcp/mcp_04_04_mdq.md`.

## Out of Scope
`allowed_dirs` semantics.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Never loosen a check.

## Traceability
- **Workflow phase**: N/A: manually filed
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-011101
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_path_jail.py`
