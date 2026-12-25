# Simplify the authorization update route

## Priority
Low

## Summary
Remove the multi-field scaffolding from `update_topics_authorization()`, which updates exactly one field.

## Background
The route replaces `consumer_authorization` only. ADR-013 fixes the audit detail form `<name>:<changed_count>;persistent:false`.

## Problem
The function keeps a `replacements` dict with one key, a `changed` flag plus a `counts` dict that holds at most one entry, then sums the dict and joins it back into one string. It is about 90 lines long.

## Reason for Change
The generic shape hides the single no-op decision inside a security-relevant route.

## Implementation Intent
Compute one changed count, return early for the no-op, and pass the one field to `dataclasses.replace()`.

## Target Files or Areas
- `scripts/eventbus/admin_route.py`

## Required Changes
- Replace `replacements`, `changed`, and `counts` with the single field and count.
- Build the audit detail string directly.

## Constraints
- Response fields, status codes, validation order, the audit record (including the detail string), and the publish race handling are unchanged.

## Acceptance Criteria
- `tests/eventbus/test_admin_topics_authorization.py` passes unmodified.
- ruff, mypy, and `uv run pytest tests/eventbus` pass.

## Testing Expectations
- Run `uv run pytest tests/eventbus/test_admin_topics_authorization.py`.

## Documentation Impact
N/A: behavior is unchanged.

## Out of Scope
- TTL handling, decommission route, and authorization rules.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
No behavior change; do not alter the validation or comparison order.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170232
- **Related target files**: `scripts/eventbus/admin_route.py`
