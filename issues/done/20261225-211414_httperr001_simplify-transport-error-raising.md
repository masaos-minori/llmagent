# Make HttpTransport error building return only

## Priority
Low

## Summary
`_transport_error` either returns or raises depending on a flag, which also drops the explicit exception cause.

## Background
N/A: covered by Summary

## Problem
- `_failure_error` passes `break_flag=True`, so the exception is raised inside the helper and `raise self._failure_error(...) from e` in `call` never runs its `raise ... from e`; `__cause__` is unset.
- Exhaustion raises `TransportError(msg)` with `stage=""`, documented as nothing sent, even when every attempt got an HTTP response.

## Reason for Change
The control flow reads as the opposite of what happens.

## Implementation Intent
The helper builds, logs and returns; callers raise with `from`.

## Target Files or Areas
- `scripts/shared/http_transport.py`
- `tests/shared/test_http_transport.py`

## Required Changes
- Remove `break_flag`.
- Keep message text and `stage` values.

## Constraints
Fail-closed write handling (ADR-004) and message text are unchanged.

## Acceptance Criteria
- No `break_flag`.
- A failed call's `TransportError.__cause__` is the httpx or ValueError exception.

## Testing Expectations
`uv run pytest tests/shared`, ruff, mypy.

## Documentation Impact
N/A: no documented behaviour changes.

## Out of Scope
- Changing the `stage` value on retry exhaustion.

## Dependencies
N/A: none

## Unresolved Questions
Whether exhaustion after HTTP responses should report `stage="response"`: it changes intent-state handling in `agent/tool_runner.py`, so it is not part of this issue. Needs confirmation.

## AI Implementation Instruction
Refactor only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211414
- **Related target files**: `scripts/shared/http_transport.py`, `tests/shared/test_http_transport.py`

## Verification (2026-12-25)
- Confirmed: `break_flag=True` raises inside the helper, leaving `__cause__` unset; exhaustion raises with stage "" even after HTTP responses.
- Decision: that stage stays as is (recommendation of the issue).
