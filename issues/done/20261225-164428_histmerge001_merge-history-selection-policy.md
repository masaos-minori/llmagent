# Merge history_selection_policy into context_assembly

## Priority
Low

## Summary
Move the two functions of `history_selection_policy.py` into their only production user, `context_assembly.py`.

## Background
The refactoring guidelines ask to merge files of 2 KB or less; `rules/coding-conditional.md` sets the conditions. The module is a leaf with one production importer.

## Problem
`Explicit in code`: `wc -c scripts/agent/history_selection_policy.py` reports 1743 bytes, and `rg -n 'history_selection_policy' scripts` shows `agent/context_assembly.py` as the only importer.

## Reason for Change
A separate file for two small helpers adds navigation cost without an independent boundary.

## Implementation Intent
Move the code unchanged, update imports and the documents that cite the path, and compare `lint-imports` before and after.

## Target Files or Areas
- `scripts/agent/history_selection_policy.py`
- `scripts/agent/context_assembly.py`
- `tests/agent/test_history_selection_policy.py`
- `docs/10_adr/`

## Required Changes
- Move the functions into `context_assembly.py` and delete the module.
- Update the test imports.
- Update the Implementation References entry of the ADR that lists the file (`rg -ln history_selection_policy docs/10_adr`).

## Constraints
- Function behavior and names must not change.
- `context_assembly.py` must stay within the limit checked by `tools/check_module_size.py`.
- Per-candidate owner approval is required by the merge policy.

## Acceptance Criteria
- `rg -n 'history_selection_policy' scripts docs` returns nothing.
- The moved tests and `lint-imports` pass.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, and `uv run pytest tests/agent`.

## Documentation Impact
Update the ADR path reference. Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- Other small modules: they have several importers or a recorded split decision.

## Dependencies
N/A: none

## Unresolved Questions
Resolved: the user instructed taking the recommended option for owner decisions, so this merge is approved.

## AI Implementation Instruction
Obtain approval, then move the code without editing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164428
- **Related target files**: scripts/agent/history_selection_policy.py, scripts/agent/context_assembly.py, tests/agent/test_history_selection_policy.py, docs/10_adr/
