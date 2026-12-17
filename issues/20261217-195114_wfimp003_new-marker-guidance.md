# Consolidate the rules for names a procedure creates or cites and add fix hints to the stale-reference output

## Priority
Medium

## Summary
The rules that decide whether a name in a procedure document is stale are spread over several places, and the detector's findings do not say how to fix them. Put the rules in one checklist and add a fix hint to each finding type.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. Errors repeated during the batch: new symbols or a new target file not marked `(new)`, names that belong to another plan's not yet executed procedures written in backticks, a line citation beyond the file's length read as an out-of-bounds finding, and a placeholder written like an import statement reported as a missing import. The `(new)` rules appear in several places of `templates/implementation-procedure.md`. `tools/mark_procedure_new_symbols.py` exists, but the workflow text points to it only from `workflow-edge.md` of the procedure skill (and from the implementation skill), not from the Step 3c text that generates documents.

## Problem
The generator author learns each rule by failing a check, one finding at a time, after the documents are already written.

## Reason for Change
Each failure costs a regenerate or edit cycle; the batch had at least five.

## Implementation Intent
Write one checklist section in the template (names created, names cited from other plans, line citations, placeholders) and link it from Step 3c. Extend the stale-reference tool's messages with a one-line hint per finding type that names the fix (the marker tool for symbols, `(new)` after the Target file path for a missing source file, plain words for another plan's names).

## Target Files or Areas
- `templates/implementation-procedure.md`
- `skills/plan-to-implementation-procedure/workflow.md`
- `tools/detect_stale_references.py`
- `tests/tools/test_detect_stale_references.py`

## Required Changes
- Add one checklist subsection to the template and remove the scattered restatements it replaces (keep the normative sentences).
- Reference the checklist and `tools/mark_procedure_new_symbols.py` from Step 3c of the workflow.
- Add a hint line to each mismatch kind in the detector's output without changing exit codes.
- Add tests for the hint text of at least the missing-symbol, missing-import and missing-source cases.

## Constraints
Detection rules and exit codes of the detector must not change. Documents already generated must still pass.

## Acceptance Criteria
- The template has one checklist for created and cited names.
- Each finding kind printed by the detector carries a fix hint.
- Detection results on the existing test fixtures are unchanged.

## Testing Expectations
Unit tests for hint output; `uv run python tools/detect_stale_references.py` on existing fixtures; docs and workflow-item gates.

## Documentation Impact
The template and the workflow text; the tool's `tools/TOOL_DESCRIPTIONS.md` row if output is described.

## Out of Scope
Auto-marking names as new (the marker tool stays operator-driven); changing detection rules.

## Dependencies
- Related: issues/20261217-195124_wfimp013_workflow-restatement-audit.md (audit of restated rules; coordinate edits to the same workflow file).

## Unresolved Questions
- Whether the detector's current messages already carry a hint for some kinds: unknown; the observed messages carried none.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195114
- **Related target files**: `templates/implementation-procedure.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`
