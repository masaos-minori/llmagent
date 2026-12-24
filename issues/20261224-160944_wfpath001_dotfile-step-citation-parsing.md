# Recognize dot-leading file names in Implementation step citations

## Priority
High

## Summary
Two workflow tools ignore a backticked root file whose name starts with a dot, such as `.importlinter`. Make them read such citations.

## Background
Found while processing the layerdoc001 plan, whose first target is `.importlinter`.

## Problem
`Explicit in code`: the citation patterns in `tools/append_plan_work_items.py` (`PATH_RE`) and `tools/generate_requirement_traceability.py` (`_PATH_RE`) require a slash, or at least one character before the extension dot. Matching them against a backticked `.importlinter` or `.gitignore` returns nothing, while `rules/env.md` and `pyproject.toml` match (verified by running both patterns). As a result `tools/finish_plan_procedures.py` stopped with `no phase cites this row` although a step cites the file, and the traceability table showed no implementation step.

## Reason for Change
A valid Plan cannot be closed by the tools. The layerdoc001 plan was closed by hand with the user's approval.

## Implementation Intent
Accept a dot-leading name as a path citation in both readers, sharing one rule if that keeps the change small. Do not widen the pattern so far that ordinary backticked text is read as a path.

## Target Files or Areas
- `tools/append_plan_work_items.py`
- `tools/generate_requirement_traceability.py`
- `tests/tools/test_append_plan_work_items.py`
- `tests/tools/test_generate_requirement_traceability.py`

## Required Changes
- Make both citation patterns match a dot-leading root file name.
- Add a test for each tool that uses such a target row.
- Check other readers of step citations for the same limitation.

## Constraints
Existing citations must be read as before. A bare extension mentioned in prose must not turn into a new false citation that changes a verdict.

## Acceptance Criteria
- A Plan whose target row is `.importlinter` gets its phase number in the traceability table.
- `tools/append_plan_work_items.py` accepts a document for that row when a step cites it.
- `uv run pytest tests/tools/test_append_plan_work_items.py tests/tools/test_generate_requirement_traceability.py` passes.

## Testing Expectations
Unit tests for both tools, lint, type check, and the validation gates.

## Documentation Impact
N/A: no documented behavior changes.

## Out of Scope
Changing the Plan or procedure formats; editing archived Plans.

## Dependencies
N/A: none

## Unresolved Questions
Whether other workflow tools share the limitation needs confirmation.

## AI Implementation Instruction
Reproduce with a failing test first. Keep the change to the citation patterns.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-155252_layerdoc001_agent-mcp-layer-wording.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-160944
- **Related target files**: `tools/append_plan_work_items.py`, `tools/generate_requirement_traceability.py`, `tests/tools/test_append_plan_work_items.py`, `tests/tools/test_generate_requirement_traceability.py`
