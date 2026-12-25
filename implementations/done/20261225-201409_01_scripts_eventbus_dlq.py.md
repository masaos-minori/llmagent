## Goal
Give `scripts/eventbus/dlq.py` one promotion step and one maximum-failure-count query.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add `_promote_event()` and `_max_failure_count()`; delete `_shared_promote()` and `_shared_promote_single()`.

## Assumptions
N/A: none

## Design decisions
- The caller passes the timestamp, so a sweep keeps one timestamp per cycle.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/eventbus/dlq.py`
### Procedure
Modify: add `_promote_event()` and `_max_failure_count()`; delete `_shared_promote()` and `_shared_promote_single()`.
### Method
Edit in place; no behavior change.
### Details
A change to the transaction must be made twice today.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no security impact.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/eventbus -q`, ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`UPDATE events SET dlq_at` appears once in `dlq.py`, `rg -n _shared_promote scripts tests` returns no hit, and `tests/eventbus` passes without edits to assertions. Both rebuild sites call the helper.

## Out of Scope
The promotion predicate, outbox retry rules and file format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-201518 | 20261225-201518 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-201518 | 20261225-201518 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-201518 | 20261225-201518 | Implemented and verified |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-170231_dlqpromo001_merge-duplicate-dlq-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-201403_dlqpromo001_merge-duplicate-dlq-promotion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-201409
- **Related target files**: `scripts/eventbus/dlq.py`
