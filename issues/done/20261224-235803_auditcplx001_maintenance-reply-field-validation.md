# maintenance_reply accepts a bool as a count and is hard to extend

## Priority
Medium

## Summary
Validate reply fields through a per-field table and reject `bool` where a count is required.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`maintenance_reply` checks a count with `isinstance(value, int)`, which accepts `True`. The function has complexity 19 (`ruff check --select C901`) from one branch per field.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/audit_store/maintenance_protocol.py`
- `tests/audit_store`

## Required Changes
- Move each field rule into a small validator and dispatch by field name.
- Reject `bool` for count fields.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- `True` as a count raises `ProtocolError`.
- Existing error messages are unchanged.
- The function passes the C901 check.

## Testing Expectations
Unit tests; ruff, mypy, pytest.

## Documentation Impact
None.

## Out of Scope
The wire format and reply field names.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235803
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store`
