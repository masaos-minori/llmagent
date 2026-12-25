# Return named results from the session consistency collectors

## Priority
Low

## Summary
Replace the positional tuples in `session_consistency.py` with frozen dataclasses and remove the pass-through enum aliases.

## Background
`issues/done/20261223-004412_dbref013_rag-consistency-result-types.md` did this for the RAG collectors only. `issues/done/20261224-205529_r2db001_dblayer-code-quality.md` added `_probe` but kept the tuples.

## Problem
- `_check_canonical_relations` (`session_consistency.py:82`) returns 8 integers and `_check_canonical_values` (`:126`) returns 6; `check_session_consistency` (`:237`) restates them as all-zero default tuples and unpacks them by position, so a swapped order type-checks.
- `_EVENT_TYPE_VALUES`, `_RESOLUTION_STATE_VALUES`, `_RELATION_TYPE_VALUES` (`:35-37`) only rename the `shared.episodic_values` imports.
- The three `NOT IN (?,...)` statements (`:133-141`) hard-code the placeholder count of those vocabularies.

## Reason for Change
Adding a counter means editing several parallel lists, and adding a vocabulary value would turn the value check into a diagnostic error.

## Implementation Intent
Return two frozen dataclasses with zero defaults; use the shared vocabularies directly and generate the placeholders from their length.

## Target Files or Areas
- `scripts/db/session_consistency.py`
- `tests/db/test_session_consistency.py`

## Required Changes
- Define the two result types and copy their fields into the report.
- Delete the three aliases and update the tests that import them.
- Build the placeholder lists from the vocabulary tuples.

## Constraints
Report fields, query results, per-group error isolation, and diagnostic messages are unchanged.

## Acceptance Criteria
- No tuple of more than two values is unpacked in `check_session_consistency`.
- `rg -n '_EVENT_TYPE_VALUES|_RESOLUTION_STATE_VALUES|_RELATION_TYPE_VALUES' scripts tests` returns nothing.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/db`.

## Documentation Impact
Update the module docstring comment that describes the local enum names.

## Out of Scope
Check rules and the schema fingerprint gate.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep each group's `_probe` guard separate.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165433
- **Related target files**: scripts/db/session_consistency.py

## Verification (adversarial, 2026-12-25)
- Confirmed: 8- and 6-integer tuples, three aliases read only by `tests/db/test_session_consistency.py`, fixed placeholder counts. The generated placeholders give the same SQL text today.
