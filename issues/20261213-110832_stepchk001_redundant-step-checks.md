# Measure and remove redundant structure checks around work item steps

## Priority
Low

## Summary
Find out how often an explicit `check_workitem_structure.py` call and a `run_validation_gates.py` run cover the same work item file in one step, then remove the duplicated call from the workflow text, or let the status-changing tool run the check once in process.

## Background
Verified against master at 9e70fe4ff (labels per `skills/DESIGN.md`):
- `Operationally observed` (29 session transcripts under the project's Claude session store, 2026-11-29 to 2026-12-13, Bash calls that name `tools/*.py`): `manage_workitem_stage.py` was called 1206 times, `run_validation_gates.py` 1175 times, and `check_workitem_structure.py` 942 times. Calls that follow one another in the same session: `manage_workitem_stage` then `run_validation_gates` 36 times, `check_workitem_structure` then `run_validation_gates` 33 times, and the reverse order 32 times. Adjacency does not show that the second call was needed or redundant.
- `Explicit in code`: `tools/_validation_gate_defs.py` maps the gate `check_workitem_structure` to `tools/check_workitem_structure.py --file <changed files>` for `issues/*.md`, `plans/*.md`, and `implementations/*.md` in fast mode, so a gate run already checks every changed work item file.
- `Explicit in docs`: `skills/issue-creator/workflow.md` Step 10.4 and `skills/plan-to-implementation-procedure/workflow.md` (the check on the written procedure) prescribe an explicit structure check on the file just written. `skills/code-implementation/workflow.md` Step 3e and Step 5 prescribe one `run_validation_gates.py` run after the edits. The explicit check before reading a procedure (`code-implementation` and `plan-to-implementation-procedure`) has a different purpose, a fail-fast guard, and is not the target of this issue.
- `Explicit in code`: `tools/_inprocess_checks.py` `run_checker` already runs `check_workitem_structure.py` and `detect_stale_references.py` in process, and `tools/finalize_plan.py` and `tools/finalize_procedures.py` already bundle several checks into one call.
- `Explicit in data` (measured 2026-12-13 on this host): one `check_workitem_structure.py --file` run takes about 0.12 s, so the saving per call is small; the cost is steps and tokens, not wall time.
- `Needs confirmation`: how many of the adjacent pairs above run on the same file with no edit in between. A scaffolded file straight after `generate_workitem.py` reports template leftovers by design, so those pairs are not redundant.

## Problem
Workflow text and tools can ask for the same structure check on the same file twice within one step, once explicitly and once through the gate run. The observed overlap is unmeasured, and no workflow says which of the two is the authoritative check for a step.

## Reason for Change
Each duplicated call adds a command, an output to read, and a place where the workflow text can drift from the gate table. Nothing fails today, so the change is not time-sensitive.

## Implementation Intent
First measure: from the transcripts or from a small number of recorded runs, count the pairs that run on the same unchanged file. Then choose per step, preferring the smaller change:
- Where a gate run always follows in the same step, remove the explicit structure check from the workflow text and say that the gate covers it.
- Where no gate run follows (for example `issue-creator` Step 10.4 before a commit), keep the explicit check.
- Only if the measurement shows repeated pairs after a status change, let `manage_workitem_stage.py` run the structure check on the file it just changed through `run_checker` and print only failures, behind an explicit option.
Keep the checkers' rules and exit codes unchanged.

## Target Files or Areas
- skills/issue-creator/workflow.md
- skills/plan-to-implementation-procedure/workflow.md
- skills/code-implementation/workflow.md
- tools/manage_workitem_stage.py (only if the in-process option is chosen)
- tools/_workitem_stage_parser.py (only if the in-process option is chosen)

## Required Changes
- Record the measurement (pairs on the same unchanged file, per workflow step) in the Plan, with the command used.
- Decide per step which check stays and which is removed, and state the decision where the step is written.
- Edit the affected workflow text so that each step names exactly one authoritative structure check.
- If the in-process option is chosen, add it with a test that asserts the printed failures and the exit code match a direct `check_workitem_structure.py` run.

## Constraints
- A skill file edit is a procedure revision, so it follows `skills/python-documentation` only where it documents code behavior; the size gate `tools/check_skill_size.py` and its baseline must not regress.
- The explicit pre-read structure check stays as it is.
- `rules/tool-gates.md` and `tools/_validation_gate_defs.py` must stay in agreement (`run_validation_gates.py drift`).

## Acceptance Criteria
- The Plan records, per workflow step, whether an explicit structure check and a gate run overlap, with the measured count.
- No workflow step asks for both an explicit `check_workitem_structure.py` call and a `run_validation_gates.py` run on the same file without a stated reason.
- `uv run python tools/run_validation_gates.py` passes after the change.
- If a tool option is added, its tests pass and `uv run python tools/check_tool_descriptions_sync.py` reports no drift.

## Testing Expectations
- Documentation-only outcome: `uv run python tools/check_skill_size.py` and `uv run python tools/check_skills_references.py`.
- Tool-option outcome: a new test under `tests/tools/` for the option, plus `uv run mypy tools/manage_workitem_stage.py` and `uv run ruff check`.

## Documentation Impact
Workflow text of the three skills changes. `tools/TOOL_DESCRIPTIONS.md` changes only if an option is added. State intent and the single authoritative check per step; do not restate the gate table.

## Out of Scope
- The pre-read fail-fast structure check.
- Merging `finalize_plan.py`, `finalize_procedures.py`, or the procedure check runners (see `issues/20261212-130111_procchk001_unify-procedure-check-runners.md`).
- Changing any checker's rules, output, or exit codes.

## Dependencies
- Related to `issues/20261212-130111_procchk001_unify-procedure-check-runners.md`: both touch how checks are bundled; neither blocks the other. If it lands first, re-verify the tool names cited here.
- Related to `issues/20261212-215343_compatshim001_check-compat-shims-costs.md` (commit-time cost of other gates); independent.

## Unresolved Questions
- How many of the adjacent pairs are on the same unchanged file? `不明` until measured.
- Is the explicit check after a write kept for fast feedback before the gate run, even when a gate follows? This is a maintainer decision.

## AI Implementation Instruction
Measure before editing. Change only the steps the measurement supports. Do not modify checker rules, gate definitions, or unrelated skill text. If the measurement shows no overlap, record that in the Plan and stop without a change.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-110832
- **Related target files**: skills/issue-creator/workflow.md, skills/plan-to-implementation-procedure/workflow.md, skills/code-implementation/workflow.md, tools/manage_workitem_stage.py, tools/_workitem_stage_parser.py
