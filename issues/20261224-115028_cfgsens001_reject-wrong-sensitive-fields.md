# Reject a wrong-typed diagnostics.sensitive_fields value

## Priority
Medium

## Summary
A non-list `sensitive_fields` silently becomes an empty set, which turns redaction off.

## Background
- `_build_diagnostics_config` in `scripts/agent/config_section_builders.py` builds an empty `frozenset` for any non-list value, by an explicit comment.
- Other keys reject a wrong type.
- Verified against the working tree on 2026-12-24.

## Problem
`sensitive_fields = "token"` disables the redaction it asks for, without any message.

## Reason for Change
It contradicts the fail-closed handling of the other keys.

## Implementation Intent
Use the strict string-list rule and keep the absent-key behavior.

## Target Files or Areas
- `scripts/agent/config_section_builders.py`
- `tests/agent`

## Required Changes
- Reject a non-list value and a non-string element.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A wrong type fails configuration loading and names the key without echoing the value.
- An absent key behaves as before.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the documents that state the changed behavior.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Confirm that no operator file relies on the lenient form.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115028
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent`
