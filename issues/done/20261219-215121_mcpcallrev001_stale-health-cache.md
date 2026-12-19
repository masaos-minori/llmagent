# Rate-limited health check can report healthy after a failed observation

## Priority
Medium

## Summary
`HttpServerLifecycleManager.verify_running_async` returns `True` whenever the last observation timestamp is within `HEALTH_RECHECK_INTERVAL_SEC`, regardless of that observation's result: `_mark_health_checked` records the time on both success and failure paths, so a failed check followed by another call inside the window reports healthy without re-checking.

## Background
`Explicit in code`: the failure path calls `_mark_health_checked` then returns `False`; a later call inside the interval returns `True` before any request (`Confirmed by repository evidence`). `lifecycle_router.py` depends on `verify_running_async` for its health verdicts.

## Problem
Within the recheck window, a failing server can be reported healthy by the next call, so a health decision can flip from false to true with no new evidence (`Explicit in code`, Confidence High).

## Reason for Change
Runtime health decisions (tool routing and lifecycle status) inherit the stale result; the semantic gap is small but decision-relevant.

## Implementation Intent
Store the last observation result per server alongside the timestamp, and return the cached result within the window instead of unconditional `True`; or restrict rate-limiting to successful observations. Choose one and test the sequence success → failure → within-window call.

## Target Files or Areas
- `scripts/agent/http_lifecycle.py`
- `scripts/agent/lifecycle_router.py` (decision consumer)

## Required Changes
- Fix the cache semantics so a failure observation cannot yield `True` inside the window.
- Add a regression test for the failure-then-within-window sequence.

## Constraints
- Keep the rate-limit purpose (bounded request frequency) intact.
- Do not change the startup readiness poll (`poll_until_ready`), which is a separate path.

## Acceptance Criteria
- A within-window call returns the cached last result, not an unconditional `True`.
- Existing rate-limit behavior for repeated calls is otherwise unchanged.

## Testing Expectations
Unit test for the three-call sequence; existing lifecycle tests must keep passing.

## Documentation Impact
The module docstring's rate-limit description must state that the cached result, not just the timestamp, is reused.

## Out of Scope
The rate-limit interval value itself; the startup poll loop.

## Dependencies
None.

## Unresolved Questions
Whether the current semantics were an intentional "assume healthy after process liveness passes" choice — `Needs confirmation`.

## AI Implementation Instruction
Only the cache-value semantics change; do not touch the interval constant or request construction.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215121
- **Related target files**: `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_router.py`
