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

Adversarial verification (2026-12-24):
- Refuted: the category is not a leftover. The approved plan `plans/done/20261204-090845_amem007_context-budget-diagnostics.md` REQ-001 and REQ-002 require a Developer category in the protected set, and `test_a_developer_message_is_its_own_category` asserts it.
- `validate_message` accepts no `developer` role, so no current producer emits one; only the type error is a defect.

## Problem
The check is a type error under strict mypy, although the category it serves is required.

## Reason for Change
The type error hides among other strict errors; the category itself stays.

## Implementation Intent
Keep the category and remove the type error.

## Target Files or Areas
- `scripts/agent/context_budget_gate.py`
- `scripts/agent/context_budget.py`

## Required Changes
- Type the compared role so that strict mypy accepts the check.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Strict mypy reports no `comparison-overlap`.
- Budget results are unchanged.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: no behavior change.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Decision (2026-12-24): Keep the category (reverses the Issue's proposal) and fix only the type error. Removing it would change an approved requirement.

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
