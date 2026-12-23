# Make generate_workitem.py refuse a duplicate Plan and prefill Issue fields

## Priority
Medium

## Summary
`generate_workitem.py --kind plan` checks only that the source Issue exists. The AI repeats the duplicate search by hand before writing, and re-types the 1:1 Issue-to-Plan fields. Add a duplicate guard and prefill those fields.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `skills/issue-to-plan/workflow.md` line 323 tells the AI to repeat Step 1b's content-based search immediately before writing (`Explicit in code`). The plan branch of `tools/generate_workitem.py` checks that the Issue file exists (`Needs confirmation`: reported by a reviewer at lines 503-510; not re-read). Step 4 of the same workflow is a 17-row mapping from Issue sections to Plan sections that the AI transcribes each run (`Explicit in code`; `rg -n 'Step 4' skills/issue-to-plan/workflow.md`). `tools/view_workitem.py` already finds Plans by source Issue (`trace`, `list --grep`).

## Problem
The duplicate check depends on the AI remembering it, and the transcription costs tokens proportional to the Issue size.

## Reason for Change
A mechanical, deterministic step is left to the AI, which is a source of operation error and extra tokens on every plan.

## Implementation Intent
Let the plan scaffold refuse (non-zero exit, no write) when a Plan with the same `Source issue` exists in `plans/` or `plans/done/`, reusing the lookup logic of `view_workitem.py`. Prefill the fields that map one to one (Goal, Priority, Background, Problem, Reason for Change) from the Issue, leaving the judgment fields to the AI.

## Target Files or Areas
- `tools/generate_workitem.py`
- `tools/view_workitem.py` (lookup logic, read or reuse)
- `tests/tools/` tests of both tools
- `skills/issue-to-plan/workflow.md` (Steps 1b, 4, 5), `quickref.md`
- `tools/TOOL_DESCRIPTIONS.md` row

## Required Changes
- Add the duplicate guard with a clear exit code and message naming the existing Plan.
- Add an opt-in or default prefill of the 1:1 fields, and document which fields are filled.
- Update the issue-to-plan text to rely on the guard (keep the manual search for the case where the tool is unavailable).
- Update the tool description.

## Constraints
- The scaffold must keep leaving all judgment fields as placeholders.
- A collision rule of `rules/filename-collision.md` is unchanged.
- The prefilled text must pass `check_workitem_structure.py` template-leftover checks only after the AI completes the rest.

## Acceptance Criteria
- Scaffolding a Plan for an Issue that already has a Plan fails without writing, and names the Plan.
- Prefilled fields equal the Issue's text for the mapped sections.
- `tools/TOOL_DESCRIPTIONS.md` and `uv run python tools/check_tool_descriptions_sync.py` agree.

## Testing Expectations
- Unit tests for the guard (existing Plan in `plans/`, in `plans/done/`, none) and for the prefill.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`skills/issue-to-plan/` and the tool description row.

## Out of Scope
- Deriving judgment fields (Risks, Unknowns, Target files).
- Changing the Plan template.

## Dependencies
- `issues/20261223-174404_wfeff005_procedure-bookkeeping-auto.md` extends `generate_workitem.py` for the procedure kind; coordinate to avoid conflicting edits.

## Unresolved Questions
- The exact current check in the plan branch of `generate_workitem.py`: `Needs confirmation`; read it first.

## AI Implementation Instruction
Read `generate_workitem.py` first and confirm the claim. If a guard already exists, report and close this issue as invalid.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `render_plan` checks only that the Issue exists. `view_workitem.py list --kind plan --dir all --source-issue {issue}` already performs the lookup.
- Constraint not stated: `tools/generate_workitem.py` is 31767 B against the 32768 B module limit, so the guard and prefill need a new module.
- Prefilling `Goal` conflicts with the rule that Goal is one verifiable sentence; prefill `Priority`, `Background`, `Problem` and `Reason for Change` only. Prefilled text can carry claims that Step 2 later refutes, so the workflow has to say it is revised after verification.
- The `wfeff005` dependency is already satisfied.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192405
- **Related target files**: `tools/generate_workitem.py`, `tools/view_workitem.py`, `skills/issue-to-plan/workflow.md`
