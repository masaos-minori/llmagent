# Replace the WorkflowDef stages assert with an explicit typed raise

## Priority
Low

## Summary
`WorkflowDef.__post_init__` validates the non-empty-stages invariant with `assert` plus a `nosec` waiver, while sibling model packages raise explicit exceptions and `skills/DESIGN.md` requires explicit exceptions instead of `assert` in business logic. Replace the assert with a typed raise and move the test pin.

## Background
`scripts/agent/workflow/models.py` `__post_init__` runs `assert self.stages, "WorkflowDef requires at least one stage"  # nosec B101 — model contract invariant; loader supplies stages`. `tests/agent/workflow/test_workflow_models.py` pins `pytest.raises(AssertionError)`. Sibling dataclasses (`agent/services/models.py`, `agent/memory/models.py`) validate in `__post_init__` with explicit raises. `wfaudit013` removed the adapter's production asserts but did not reach this model site; bandit's CI gate (medium+) never sees B101, so the `nosec` comment is a standing waiver no gate requires.

## Problem
The invariant check vanishes under `python -O`, and the failure type is `AssertionError`, outside the workflow package's typed error vocabulary — the same posture wfaudit013 already rejected for the adapter.

## Reason for Change
Convention consistency on a model boundary that sibling packages already implement explicitly; it also removes the only remaining `nosec` waiver in the workflow package before any future assert audit re-flags it.

## Implementation Intent
Raise `ValueError` (or `WorkflowLoadError` if the owner wants the workflow-typed variant) in `__post_init__` with the same message, delete the `nosec` waiver, and change the test pin from `AssertionError` to the new type.

## Target Files or Areas
- `scripts/agent/workflow/models.py` (`WorkflowDef.__post_init__`)
- `tests/agent/workflow/test_workflow_models.py`

## Required Changes
- Explicit raise replaces the assert.
- `nosec` suppression deleted.
- Test expectation updated to the raised type.

## Constraints
- The message text stays informative for loader diagnostics.
- No behavior change for valid definitions (the loader path supplies non-empty stages today).

## Acceptance Criteria
- `rg` for `nosec` in `scripts/agent/workflow/models.py` returns nothing.
- The model test asserts the new exception type.
- `uv run bandit -q -r scripts/agent -c pyproject.toml` reports no new finding.

## Testing Expectations
Targeted pytest on `tests/agent/workflow/test_workflow_models.py`. No full-suite run.

## Documentation Impact
None expected.

## Out of Scope
Other packages' asserts; the loader's own validation (flowrev014 settled it).

## Dependencies
- `skills/DESIGN.md` explicit-exceptions rule — the convention being enforced.
- `issues/done/20261107-203226_wfaudit013_adapter-production-asserts.md` (landed) — the precedent posture.

## Unresolved Questions
- Whether the owner prefers plain `ValueError` or a workflow-typed error class here (`Needs confirmation`; either satisfies the issue).

## AI Implementation Instruction
Single-site change plus its test pin. Do not touch the loader's validation chain.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-020100
- **Related target files**: `scripts/agent/workflow/models.py`, `tests/agent/workflow/test_workflow_models.py`
