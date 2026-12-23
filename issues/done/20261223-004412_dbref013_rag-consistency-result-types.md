# Return named results from the rag consistency collectors

## Priority
Low

## Summary
`check_rag_consistency` moves collector results as long positional tuples.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. `_collect_basic_counts` (6 values) and `_collect_affected_identifiers` (8 values) have one caller each, `check_rag_consistency`; no test imports them. `session_consistency` has its own same-named `_collect_basic_counts`, which is not affected. Both modules are under the size limit.

## Problem
`Explicit in code`: it pre-initializes eight identifier variables with `(None,) * 8` and unpacks `_collect_affected_identifiers` positionally; `_collect_basic_counts` returns six integers the same way. Several neighbors share a type, so a swapped order would type-check.

## Reason for Change
The function is long and every new counter adds to three parallel lists.

## Implementation Intent
Return frozen dataclasses with default values and copy their fields into the report.

## Target Files or Areas
- `scripts/db/rag_consistency.py`
- `scripts/db/rag_consistency_queries.py`
- `tests/db/`

## Required Changes
- Define result dataclasses for the two collectors.
- Replace the positional unpacking.

## Constraints
- `RagConsistencyReport` fields, finding order and the unverified-on-error behavior are unchanged.
- Keep both modules under the size limit.

## Acceptance Criteria
- No positional unpacking of more than three values remains in `check_rag_consistency`.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Probe SQL and severity rules.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep each probe's separate exception guard.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004412
- **Related target files**: `scripts/db/rag_consistency.py`, `scripts/db/rag_consistency_queries.py`, `tests/db/`
