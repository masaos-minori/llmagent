# Stop warning about the internal source marker on every restored message

## Priority
Medium

## Summary
Loading a session must warn only about messages that are actually invalid.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: restore appends each message with a `source` marker for validation (`scripts/agent/context.py:196`), and `validate_message` rejects unknown keys (`scripts/agent/message_schema.py:90`).
- `Verified by test` (direct call): `validate_message` on a user message carrying the marker returns `Unexpected keys: {'source'}`.

## Problem
Every restored message logs `Sanitizing invalid message`, which hides real anomalies.

## Reason for Change
The warning is the only signal for a tampered or corrupt stored row.

## Implementation Intent
Treat the marker as validation metadata rather than a message key, without relaxing the ephemeral-key check.

## Target Files or Areas
- `scripts/agent/context.py`
- `scripts/agent/message_schema.py`

## Required Changes
- Exclude the marker from the unknown-key check.

## Constraints
Ephemeral keys from restored rows must still be rejected.

## Acceptance Criteria
- Restoring a clean session logs no sanitizing warning.
- A restored row with an ephemeral key is still stripped and logged.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Not required.

## Out of Scope
The message whitelist for real message keys.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not add `source` to the per-role whitelist in a way that lets stored rows set a trusted source.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211812
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/message_schema.py`
