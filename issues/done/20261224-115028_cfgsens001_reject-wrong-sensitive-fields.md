# Reject a wrong-typed diagnostics.sensitive_fields value

## Priority
Medium

## Summary
A non-list `sensitive_fields` silently becomes an empty set, which drops the operator's additional redaction fields.

## Background
- `_build_diagnostics_config` in `scripts/agent/config_section_builders.py` builds an empty `frozenset` for any non-list value, by an explicit comment.
- Other keys reject a wrong type.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed the silent fallback; the built-in `_SENSITIVE_FIELDS` still apply, so only the operator's additions are lost, not all redaction.
- An existing characterization test pins the fallback on purpose and must change.
- `config/agent.toml` does not set the key.

## Problem
`sensitive_fields = "token"` does not redact `token` as asked, without any message.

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

Decision (2026-12-24): Reject; no shipped config file uses the lenient form.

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
