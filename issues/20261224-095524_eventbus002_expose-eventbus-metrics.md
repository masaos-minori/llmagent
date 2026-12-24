# Count publish and ACK events and expose EventBus metrics

## Priority
Low

## Summary
Publish, ACK, NACK, and DLQ promotion are not counted, and no `/metrics` endpoint exposes the counters.

## Background
- ADR-006 records this as a known gap.

## Problem
The counters that exist cannot be scraped.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Add the missing counters and an authenticated `/metrics` route.

## Target Files or Areas
- `scripts/eventbus/app.py`
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

## Required Changes
- Add counters and the route under the existing authentication policy.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The route returns the counters to an authorized caller only.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update ADR-006 and the eventbus docs.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095524
- **Related target files**: `scripts/eventbus/app.py`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
