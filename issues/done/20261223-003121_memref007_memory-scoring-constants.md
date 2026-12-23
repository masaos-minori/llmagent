# Name the scoring constants after what they bound

## Priority
Low

## Summary
The recurrence cap reuses the recency constant and the recency window default duplicates a shared default.

## Background
Verification 2026-12-23: **Confirmed.** The comment on `_RECENCY_MAX_BOOST` shows the shared cap was written down, so this is a naming change only; the values (0.2 cap, 0.1 repository, 0.15 branch, 7-day window) stay.

## Problem
`scoring.score` caps the recurrence factor with `_RECENCY_MAX_BOOST`; `_RECENCY_DAYS` restates the window that `shared.memory_defaults.MEMORY_RECENCY_DAYS` owns; the branch bonus is written as an unnamed addition (Explicit in code).

## Reason for Change
Changing the recency weight silently changes the recurrence cap.

## Implementation Intent
Introduce separate named constants and use the shared default.

## Target Files or Areas
- `scripts/agent/memory/scoring.py`
- `tests/agent/memory/test_memory_retriever.py`

## Required Changes
- Add a recurrence cap constant and a branch-match constant.
- Use the shared recency default.

## Constraints
Scores for existing inputs must be identical.

## Acceptance Criteria
- Each factor has its own constant.
- Scoring tests pass unchanged.

## Testing Expectations
Scoring and retriever tests.

## Documentation Impact
None expected.

## Out of Scope
Weight tuning.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep numeric results unchanged.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003121
- **Related target files**: `scripts/agent/memory/scoring.py`, `tests/agent/memory/test_memory_retriever.py`
