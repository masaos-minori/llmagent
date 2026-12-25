# Merge the duplicated DLQ promotion steps

## Priority
Medium

## Summary
Give `scripts/eventbus/dlq.py` one promotion step and one record-rebuild step, and remove the pass-through private wrappers.

## Background
Inline promotion and the orphan sweep must have the same transaction: stamp `dlq_at`, insert the outbox row, commit, count (ADR-006 INV-13 and the outbox order).

## Problem
`_shared_promote()` and `_shared_promote_single()` repeat that block. `sweep_orphans()` and `promote_single()` do nothing but call them. Separately, `reconcile_missing_dlq_files()` and `_rebuild_event_record()` repeat the maximum-failure-count query and record construction.

## Reason for Change
A change to the promotion transaction has to be made twice, and a missed copy would break the rule that a DLQ state always has an outbox request.

## Implementation Intent
Keep the public names `promote_single()` and `sweep_orphans()` (ADR-006 and callers use them) and let both use one private helper that promotes one event and reports whether this call did it.

## Target Files or Areas
- `scripts/eventbus/dlq.py`
- `tests/eventbus/` DLQ tests

## Required Changes
- Add one helper for stamp, outbox insert, commit, and counter for a single event.
- Move the sweep loop into `sweep_orphans()` and the logging into `promote_single()`; delete `_shared_promote()` and `_shared_promote_single()`.
- Add one helper for the maximum consumer failure count and use it in both rebuild sites.

## Constraints
- One commit per promoted event, the rowcount guard, the metric increments, and the inline-only warning log are unchanged.
- The sweep uses one timestamp per cycle, as now.

## Acceptance Criteria
- `UPDATE events SET dlq_at` appears once in `dlq.py`.
- `rg -n '_shared_promote' scripts tests` returns no hit.
- `uv run pytest tests/eventbus` passes without edits to assertions; ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run `uv run pytest tests/eventbus`; confirm a test covers a sweep over already-promoted and newly promotable events, and add one if missing.

## Documentation Impact
N/A: public names and behavior are unchanged.

## Out of Scope
- The promotion predicate, outbox worker retry rules, and file format.

## Dependencies
`ebcol001` and `ebjson001` (filed the same day) edit `dlq.py`; implement them first.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not merge the two callers' transactions into a batch commit.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170231
- **Related target files**: `scripts/eventbus/dlq.py`, `tests/eventbus/` DLQ tests
