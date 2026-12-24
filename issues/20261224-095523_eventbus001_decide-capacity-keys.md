# Decide the meaning of publish_rate and subscriber_count

## Priority
Medium

## Summary
`publish_rate` is validated but unused, and `subscriber_count` only affects the health report.

## Background
- The eventbus configuration documentation records both as known gaps.

## Problem
The keys look like capacity limits and limit nothing.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Either enforce a publish rate limit and a subscriber cap, or remove `publish_rate` and rename the health threshold.

## Target Files or Areas
- `scripts/eventbus/config.py`
- `scripts/eventbus/health_route.py`
- `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

## Required Changes
- Implement the owner's choice and update the documentation.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Each key either limits what its name says or no longer exists.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update eventbus_07.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Enforce the limits, or remove the key?

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095523
- **Related target files**: `scripts/eventbus/config.py`, `scripts/eventbus/health_route.py`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
