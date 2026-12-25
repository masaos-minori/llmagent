# Remove leftovers of the removed consumer-less ACK path

## Priority
Low

## Summary
Simplify `scripts/eventbus/ack_route.py` now that only the consumer-scoped ACK exists.

## Background
`_do_ack()` was shared logic for two ACK routes; the consumer-less one was removed.

## Problem
`_do_ack()` takes a `cfg` argument it never reads (`ruff check --preview --select ARG001`), so `ack_event()` fetches the config only to pass it. Its principal is typed optional with a misleading private-prefixed name. A docstring narrates the removed path. `ack_route.py` and `subscribe_route.py` import repository functions inside function bodies although the imported modules do not import the routes.

## Reason for Change
The unused parameter and history text suggest a second ACK path still exists.

## Implementation Intent
Fold or slim the helper, remove the unused parameter, and move the imports to module level.

## Target Files or Areas
- `scripts/eventbus/ack_route.py`
- `scripts/eventbus/subscribe_route.py` (one deferred import)
- `tests/eventbus/test_eventbus_replay_floor.py` (patches the repository module)

## Required Changes
- Remove the `cfg` parameter and the now-unused `get_config()` call in `ack_event()`.
- Either inline `_do_ack()` into `ack_event()` or keep it with only used parameters, whichever keeps functions under the project limits.
- Delete the narration about the removed path.
- Move the deferred `eventbus` imports to the top where no import cycle results. Where a test patches the source module, access the function through the module so the patch still applies.

## Constraints
- Status codes, response bodies, check order, locking, logs, and metrics are unchanged.

## Acceptance Criteria
- `ruff check --preview --select ARG001 scripts/eventbus/ack_route.py` is clean.
- `uv run pytest tests/eventbus`, lint-imports, ruff, and mypy pass without weakened assertions.

## Testing Expectations
- Run `uv run pytest tests/eventbus`.

## Documentation Impact
Regenerate the EventBus reference only if a public signature changes.

## Out of Scope
- NACK rules and authorization.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep `authorize_event_pair()` and its call position before any delivery write.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170231
- **Related target files**: `scripts/eventbus/ack_route.py`, `scripts/eventbus/subscribe_route.py` (one deferred import), `tests/eventbus/test_eventbus_replay_floor.py` (patches the repository module)
