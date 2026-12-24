# the SSE idle timeout code contradicts its comments

## Priority
Low

## Summary
Remove dead code and correct the comments about heartbeats in the live subscribe loop.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_live_events` assigns `_last_activity_time` and never reads it. Its comment and the docstring of `test_subscribe_heartbeat_resets_idle_timeout` say a heartbeat resets the idle timeout, but the code measures only the last event. `eventbus_07_configuration-and-operations.md` documents the code behaviour. `getattr(cfg, "sse_idle_timeout", ...)` is also redundant: the dataclass declares the field.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/eventbus/subscribe_route.py`
- `tests/eventbus/test_eventbus_subscribe.py`

## Required Changes
- Remove the unused variable and the wrong comment.
- Read `cfg.sse_idle_timeout` directly.
- Rename and redocument the test to state the documented behaviour, and assert the disconnect time.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- An idle subscriber receiving only heartbeats is disconnected after the idle timeout, and a test asserts it.

## Testing Expectations
Existing subscribe tests; ruff, mypy, pytest.

## Documentation Impact
None: the documents already match.

## Out of Scope
The timeout behaviour itself.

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
- **Generated at**: 20261224-235805
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_subscribe.py`
