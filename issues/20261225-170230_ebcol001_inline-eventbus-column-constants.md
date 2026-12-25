# Remove the EventBus column name constants module

## Priority
Low

## Summary
Write the column names directly in the EventBus SQL and delete `scripts/eventbus/_constants.py`.

## Background
The module was created to share column names across repository modules (`issues/done/20260920-151726_eb001_refactor-eventbus-column-constants-and-add-layer-documentation.md`). Most SQL in the package already writes column names literally.

## Problem
`_constants.py` is a module under 2 KB of private names imported across modules. `_COL_SEQ` and `_COL_OFFSET` have no user (`rg -n '_COL_SEQ|_COL_OFFSET' scripts`). The remaining uses interpolate constants into SQL, which forces `# nosec B608` suppressions on otherwise static statements and hides the query text. The import sites in `delivery_repo.py` and `dlq_repo.py` carry a comment about a deferred import that is not deferred.

## Reason for Change
The indirection makes static SQL look dynamic and needs security suppressions that can mask a real finding.

## Implementation Intent
Replace each interpolation with the literal column name and remove the suppressions that become unnecessary.

## Target Files or Areas
- `scripts/eventbus/_constants.py`
- `scripts/eventbus/delivery_repo.py`
- `scripts/eventbus/dlq_repo.py`
- `scripts/eventbus/dlq.py`

## Required Changes
- Inline the column names in SQL text and row access.
- Delete `_constants.py` and its imports, including the misleading `noqa` comments on the import lines.
- Remove each `# nosec B608` whose statement no longer interpolates anything; keep those that still interpolate a fragment.

## Constraints
- The executed SQL text is semantically identical and every value stays parameter-bound.
- `schema.sql` is unchanged.

## Acceptance Criteria
- `rg -n '_COL_|eventbus._constants' scripts tests docs` returns no hit.
- `uv run bandit -r scripts/eventbus -c pyproject.toml -ll` reports no new finding.
- `uv run pytest tests/eventbus`, ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run `uv run pytest tests/eventbus`.

## Documentation Impact
N/A: no document names the module.

## Out of Scope
- Query logic and transaction boundaries.

## Dependencies
N/A: none. `ebjson001` and `dlqpromo001` (filed the same day) touch some of the same files; implement this one first.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Mechanical replacement only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170230
- **Related target files**: `scripts/eventbus/_constants.py`, `scripts/eventbus/delivery_repo.py`, `scripts/eventbus/dlq_repo.py`, `scripts/eventbus/dlq.py`
