# Detect drifted citations in a plan automatically and state the line-number policy in the plan template

## Priority
Medium

## Summary
Plans cite source by file and line, and these citations had drifted in several plans when procedures were generated. Add an automatic drift report to the Step 3a helpers and tell plan authors to prefer symbols to line numbers.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. Drift found in the batch: line numbers shifted in the flowrev009, flowrev005, flowrev002 and flowrev018 plans, and an import line in the flowrev020 plan was ten lines off. `tools/check_plan_citations.py` prints the cited lines for a person to compare; `tools/verify_plan_symbol_counts.py` re-measures symbol counts. Neither reports a drifted citation by itself.

## Problem
Detecting drift costs one manual comparison per citation and was done by reading.

## Reason for Change
Step 3a is the main time cost of procedure generation; part of it can be mechanical.

## Implementation Intent
Extend the citation helper (or add a mode) to report, for each citation with a backticked symbol in the same cell, whether the symbol is at the cited line, near it (give the offset) or absent. In the plan template, say that a line number is a hint and that the symbol or content identifies the location.

## Target Files or Areas
- `tools/check_plan_citations.py`
- `tests/tools/test_check_plan_citations.py`
- `templates/plan.md`
- `skills/plan-to-implementation-procedure/workflow.md`

## Required Changes
- Add the drift report with an exit code that tells whether any citation drifted.
- Add the template sentence under the Repository Evidence guidance.
- Mention the report in Step 3a.

## Constraints
Read-only. Citations without an identifiable symbol are reported as not checkable, not as drifted.

## Acceptance Criteria
- On the flowrev plans in `plans/done/` the report finds the known drifts.
- The tool distinguishes drifted, near and absent.
- The template states the policy.

## Testing Expectations
Unit tests with fixture plans and sources; run on archived plans.

## Documentation Impact
The template and Step 3a text.

## Out of Scope
Rewriting existing plans; the symbol-count verifier.

## Dependencies
- None.

## Unresolved Questions
- Whether `check_plan_citations.py` already reports drift in some mode: unknown (its docstring says it prints lines for comparison).
- Which cell shapes carry a symbol next to a citation in practice: unknown; sample archived plans first.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195118
- **Related target files**: `tools/check_plan_citations.py`, `tests/tools/test_check_plan_citations.py`, `templates/plan.md`, `skills/plan-to-implementation-procedure/workflow.md`
