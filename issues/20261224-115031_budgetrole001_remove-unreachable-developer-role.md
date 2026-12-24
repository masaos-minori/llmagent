# Remove the unreachable developer budget category

## Priority
Low

## Summary
No message can have the role `developer`, yet the budget gate handles it.

## Background
- `scripts/agent/context_budget_gate.py` compares `role == "developer"`.
- `scripts/agent/message_schema.py` accepts no such role; `context_budget.py` keeps a `DEVELOPER` category that stays empty.
- Strict mypy reports `comparison-overlap` there.
- Verified against the working tree on 2026-12-24.

## Problem
Dead code suggests a feature that does not exist.

## Reason for Change
It is unused code with a type error under strict checking.

## Implementation Intent
Delete the branch and the category.

## Target Files or Areas
- `scripts/agent/context_budget_gate.py`
- `scripts/agent/context_budget.py`

## Required Changes
- Remove the branch, the enum member, and its protected-category entry.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference to the developer category remains.
- Budget results are unchanged.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Remove the category from any document that lists it.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115031
- **Related target files**: `scripts/agent/context_budget_gate.py`, `scripts/agent/context_budget.py`
