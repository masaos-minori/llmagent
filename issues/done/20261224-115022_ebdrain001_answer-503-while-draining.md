# Answer 503 when the EventBus refuses work during shutdown

## Priority
Medium

## Summary
The drain refusal is a bare `RuntimeError` with no exception handler, so clients receive HTTP 500.

## Background
- `scripts/eventbus/route_helpers.py` raises `RuntimeError("eventbus shutting down: refusing new DB work")` twice.
- No `exception_handler` is registered under `scripts/eventbus/`.
- `tests/eventbus/test_eventbus_shutdown.py` asserts the exception type only.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: two bare raises and no exception handler.
- Missed by the Issue: the SSE generator reads through `run_with_db_lock` after the response started, so a handler alone cannot cover it.

## Problem
A planned shutdown looks like a server fault to publishers and consumers.

## Reason for Change
Clients cannot tell a retryable drain from a defect.

## Implementation Intent
Raise a named error and map it to 503.

## Target Files or Areas
- `scripts/eventbus/route_helpers.py`
- `scripts/eventbus/app.py`
- `tests/eventbus/test_eventbus_shutdown.py`

## Required Changes
- Add a named drain error and its 503 handler.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A request during drain receives 503.
- Other `RuntimeError`s still answer 500.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the documents that state the changed behavior.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Confirm that 503 is the intended signal (recommended).

Decision (2026-12-24): 503 adopted for the Plan.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115022
- **Related target files**: `scripts/eventbus/route_helpers.py`, `scripts/eventbus/app.py`, `tests/eventbus/test_eventbus_shutdown.py`
