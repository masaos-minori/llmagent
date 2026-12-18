# Make the procedure acceptance step run the same traceability check as the pre-commit hook

## Priority
High

## Summary
`finalize_procedures.py` reports OK for documents that the `workitem-traceability` pre-commit hook then rejects. Align the acceptance step with the hook so a defect is found when the documents are generated, not at commit time.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. `finalize_procedures.py` runs the structure check and the stale-reference check per procedure, and the traceability check only in `--plan-coverage` mode once per plan. The hook runs the traceability check in `--active-only` mode over all active work items, which includes the per-document target-file equality check. Result in the batch: finalize printed `OK:` and the commit then failed on 16 documents (see issues/20261217-195112_wfimp001_companion-related-targets.md for the cause of those 16).

## Problem
The acceptance step and the commit gate check different things, so a green acceptance result does not predict a passing commit.

## Reason for Change
A failure at commit time costs a fix cycle after the plan has already been archived.

## Implementation Intent
Add the per-document traceability check (the one the hook runs) to the finalize step for the plan's documents, or run the hook's check scoped to those documents. Keep the single `OK:` line when everything passes.

## Target Files or Areas
- `tools/finalize_procedures.py`
- `tests/tools/test_finalize_procedures.py`
- `.pre-commit-config.yaml` (read only, to compare the hooks that act on `issues/`, `plans/` and `implementations/`)

## Required Changes
- Run the per-document traceability check in `finalize_procedures.py` for every procedure of the plan and report failures in the existing failing-row format.
- List the other hooks that act on these three directories and state, per hook, whether finalize covers it; add coverage for the cheap ones.
- Add tests for a target-file mismatch being reported by finalize.

## Constraints
Do not change what the traceability checker detects. Keep every check running after a failure, as today.

## Acceptance Criteria
- A document with a target-file mismatch makes `finalize_procedures.py` fail and name the document.
- A plan whose documents pass the hook's check still prints exactly one `OK:` line.
- The audit of the other hooks is recorded in the issue's resolution or in the tool's docstring.

## Testing Expectations
Unit tests in the finalize test module; run the tool on a fixture with a companion mismatch.

## Documentation Impact
The tool's `tools/TOOL_DESCRIPTIONS.md` row and the Step 4 text of `skills/plan-to-implementation-procedure/workflow.md` if the described checks change.

## Out of Scope
Changing the hook configuration; changing any checker's detection rules.

## Dependencies
- Related: issues/20261217-195112_wfimp001_companion-related-targets.md (fixes the immediate cause of the observed failure; this issue prevents the class).
- Prior context: `issues/done/20261212-130111_procchk001_unify-procedure-check-runners.md` created the shared runner; its scope excluded changing what is checked.

## Unresolved Questions
- Which other pre-commit hooks on these directories are not covered by finalize: unknown; the audit is part of this issue.
- Whether running the hook's check scoped to the plan's documents is supported by the checker's arguments: unknown (the hook uses no file arguments).

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195113
- **Related target files**: `tools/finalize_procedures.py`, `tests/tools/test_finalize_procedures.py`, `.pre-commit-config.yaml` (read only, to compare the hooks that act on `issues/`, `plans/` and `implementations/`)
