# Remove the unused diff header regex from cmd_context

## Priority
Low

## Summary
cmd_context defines a diff header pattern that nothing uses.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. _DIFF_HEADER_RE occurs only at scripts/agent/commands/cmd_context.py:44, nothing in scripts/, tests/ or done issues and plans refers to it, and the module has no other use of re.

## Problem
Explicit in code (rg over scripts/ and tests/): _DIFF_HEADER_RE appears only at its definition, with a four-line comment; it is the only use of the re import.

## Reason for Change
Dead code suggests a diff feature that does not exist.

## Implementation Intent
Delete the constant, its comment and the import.

## Target Files or Areas
- scripts/agent/commands/cmd_context.py

## Required Changes
- Delete _DIFF_HEADER_RE, the comment and import re.

## Constraints
N/A: dead code.

## Acceptance Criteria
- rg finds no _DIFF_HEADER_RE.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
N/A: none

## Out of Scope
Other cmd_context code.

## Dependencies
Coordinate with issues/20261223-003829_cmdref009_merge-token-display-module.md (same file). cmdref005 was refuted and closed, so it imposes no order.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Delete only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003826
- **Related target files**: scripts/agent/commands/cmd_context.py
