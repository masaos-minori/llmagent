# Remove the unused turn result field and output tag

## Priority
Low

## Summary
`TurnResult.persist_as_assistant` and `OutputTag.RAG` have no effect in production.

## Background
- The only production `False` is set together with `action="fail"`, and the adapter checks the action first, so the `elif` on the field is always true.
- `rg 'OutputTag.RAG'` finds only the definition.
- The docstring of `tool_call_identity.py` says only `tool_runner` calls it, but `tool_state_rows.py` also imports it; the ADR-019 table and Exceptions record one production importer for the same reason.
- `tool_models.py` has three production importers, but ADR-019 lists it with zero.

## Problem
Dead state and a stale docstring.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the field and tag, simplify the branch, and correct the docstring. Do not merge small modules here: none has exactly one production importer under ADR-019.

## Target Files or Areas
- `scripts/agent/turn_result.py`
- `scripts/agent/llm_turn_runner.py`
- `scripts/agent/workflow_engine_adapter.py`
- `scripts/agent/output_tags.py`
- `scripts/agent/tool_call_identity.py`

## Required Changes
- Remove the field and replace the branch with `else`.
- Remove the tag member.
- Correct the docstring, and add a dated re-verification note to ADR-019 for the stale `tool_models` and `tool_call_identity` importer counts.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference to the removed field or member remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Annotate the ADR-019 inventory with a dated re-verification note.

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
- **Generated at**: 20261223-234527
- **Related target files**: `scripts/agent/turn_result.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/output_tags.py`, `scripts/agent/tool_call_identity.py`
