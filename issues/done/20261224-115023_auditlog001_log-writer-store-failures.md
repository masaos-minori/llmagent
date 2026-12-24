# Log the cause when the audit Writer refuses a store operation

## Priority
Medium

## Summary
The audit Writer turns store exceptions into a typed refusal without logging them.

## Background
- `scripts/audit_store/writer_server.py` catches `Exception` in the append and maintenance handlers and returns `ERR_STORE_REFUSED`.
- The module logs only at debug level.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed that both handlers return `store_refused` without a log.
- Refuted part of the framing: the handlers are not the right place. A job that fails after the request timed out never reaches them (the reply is `append_unknown`), so the log belongs in the worker loop.

## Problem
Hash-chain damage, a full disk, and a programming error look the same to the operator, in the store that holds audit evidence.

## Reason for Change
A failure in the evidence store leaves no server-side record.

## Implementation Intent
Log each refused operation with its exception type and a redacted message.

## Target Files or Areas
- `scripts/audit_store/writer_server.py`
- `tests/audit_store`

## Required Changes
- Log at error level before returning the refusal.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A forced store failure produces one error record naming the exception type.
- The reply to the client is unchanged, and no event content is logged.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None unless a document lists the Writer's log output.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115023
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store`
