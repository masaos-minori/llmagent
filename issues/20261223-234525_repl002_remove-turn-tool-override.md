# Remove the unused allowed_tools turn override

## Priority
Low

## Summary
The per-turn `allowed_tools` override is always None in production.

## Background
- `Orchestrator.__init__` accepts `allowed_tools`, which production never passes; the workflow adapter wraps the engine run in `_tool_override`.
- `mode_classification.py` does not mention `allowed_tools`, although a docstring says a mode-classified list is in force.

## Problem
Dead parameter and a misleading docstring.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the parameter and the context manager after confirming nothing writes the setting during a turn.

## Target Files or Areas
- `scripts/agent/orchestrator.py`
- `scripts/agent/workflow_engine_adapter.py`

## Required Changes
- Remove the parameter and `_tool_override`.
- Correct the docstrings.
- Update tests that pass the parameter.

## Constraints
- Check for in-turn writers of `ctx.cfg.tool.allowed_tools` first; if any exists, stop and report.

## Acceptance Criteria
- No production reference to the override remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None expected; confirm with a search of `docs/`.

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
- **Generated at**: 20261223-234525
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`
