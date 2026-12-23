# Match the Japanese word for failure in memory scoring

## Priority
Medium

## Summary
The query intent pattern uses the Simplified Chinese form of failure, so Japanese queries miss the boost.

## Background
- `_QUERY_INTENT_PATTERN` in `scoring.py` contains the Simplified Chinese word, while `extract.py` uses the Japanese one.

## Problem
A query about a failure gets no unresolved-failure boost.

## Reason for Change
It is a ranking defect found during the memory review.

## Implementation Intent
Use the Japanese form and add a test.

## Target Files or Areas
- `scripts/agent/memory/scoring.py`

## Required Changes
- Correct the character.
- Add a scoring test for the Japanese word.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A query with the Japanese word receives the boost.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None.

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
- **Generated at**: 20261223-235106
- **Related target files**: `scripts/agent/memory/scoring.py`
