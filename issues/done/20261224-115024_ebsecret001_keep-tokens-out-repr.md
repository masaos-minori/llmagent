# Keep EventBus tokens out of the configuration repr

## Priority
Medium

## Summary
`EventBusConfig` prints its token fields in the default `repr`.

## Background
- `EventBusConfig` in `scripts/eventbus/config.py` is a plain dataclass with `auth_token`, `publisher_token`, `consumer_token`, `operator_token`, `monitoring_token`, and `admin_token`.
- Nothing under `scripts/eventbus/` sets `repr=False` or registers these values as secrets.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed for the six `EventBusConfig` fields.
- Missed by the Issue: `AuthzGeneration` in `scripts/eventbus/auth.py` renders `principals`, a dict keyed by raw token, so its repr also prints every token.

## Problem
Any log or traceback that renders the object prints the tokens.

## Reason for Change
Secrecy depends on nobody printing the object.

## Implementation Intent
Mark the token fields `repr=False`, as `shared/mcp_config.py` does.

## Target Files or Areas
- `scripts/eventbus/config.py`
- `tests/eventbus/test_eventbus_config.py`

## Required Changes
- Set `repr=False` on the six token fields.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- `repr(config)` contains no token value.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: no documented behavior changes.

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
- **Generated at**: 20261224-115024
- **Related target files**: `scripts/eventbus/config.py`, `tests/eventbus/test_eventbus_config.py`
