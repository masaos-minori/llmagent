# Align the work-item tools with their templates

## Priority
Medium

## Summary
Remove three gaps that force hand-written scripts while creating plans and procedures.

## Background
Found in a 2026-12-22 review of one week of the issue, plan, and implementation flow (two session logs from that day, plus git history and work items).

- `Verified by command`: `tools/_workitem_markdown.py` matches only `AC-n` acceptance bullets; `templates/plan.md` does not ask for that id.
- `Explicit in code`: `render_implementation_procedure` in `tools/generate_workitem.py` leaves the Traceability placeholders, although it receives the plan and target path.
- `Operationally observed`: `tools/propose_step_mapping.py` reported `uncertain` steps and gaps for steps that begin with `Settle` or `Event-synchronize`.

## Problem
A correct-looking document is rejected or needs a script to finish.

## Reason for Change
Each plan and procedure pays the cost.

## Implementation Intent
State the required id in the template, fill the derivable Traceability fields at scaffold time, and make step classification independent of an open verb list or state the accepted verbs.

## Target Files or Areas
- `templates/plan.md`
- `tools/generate_workitem.py`
- `tools/propose_step_mapping.py`
- `skills/issue-to-plan/workflow.md`

## Required Changes
- Add the `AC-n` form to the template.
- Fill source plan, source issue, generated time, and related target in the procedure scaffold.
- Document the accepted step verbs or mark the step kind explicitly.
- Document the `--columns` keys `source`, `status`, and `test`.

## Constraints
- Existing documents stay valid.

## Acceptance Criteria
- A scaffolded procedure has no derivable placeholder.
- A plan written from the template yields a filled acceptance column.
- The two example verbs no longer produce a gap, or the documented rule excludes them.

## Testing Expectations
- Tool tests for both tools.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Template and skill files only.

## Out of Scope
- Redesigning the work-item formats.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: whether `tools/generate_procedures_from_spec.py` already fills Traceability.

## AI Implementation Instruction
- Check the spec-driven path before changing the scaffold.

## Verification Results
Checked on 2026-12-22 at `f922e82e1`.

- `Explicit in code`: all three gaps hold. `render_implementation_procedure` fills `{target_file_path}` only when companions are given.
- `Explicit in code`: `tools/generate_procedures_from_spec.py` and `tools/generate_repeated_procedures.py` already fill Traceability.
- `Explicit in code`: the `--columns` keys are `source`, `status`, and `test`.
- `Verified by command`: `skills/issue-to-plan/workflow.md` has 0 B of size headroom, so the documentation goes to templates.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-225615
- **Related target files**: `templates/plan.md`, `tools/generate_workitem.py`, `tools/propose_step_mapping.py`, `skills/issue-to-plan/workflow.md`
