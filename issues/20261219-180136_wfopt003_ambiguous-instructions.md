# Remove four ambiguous or stale instructions from the pipeline workflows

## Priority
Medium

## Summary
Four instructions in the pipeline workflows can lead an agent to a wrong action: a flag passed to a command that does not accept it, sub-steps whose letters do not match their execution order, a dependency check with no criterion, and a validity check left to the executor's judgment. Rewrite each so that exactly one action follows.

## Background
- `skills/code-implementation/workflow-edge.md` Batch mode (plan batch) and Batch mode (release unit) say to run Step 7 "with `--stage-only`", and name `tools/close_procedures_batch.py` in the same sentence. `uv run python tools/close_procedures_batch.py --help` lists no `--stage-only` or `--commit` option; the flag exists on `tools/manage_workitem_stage.py close-implementation`, where `skills/code-implementation/workflow.md` Step 7 calls it "still accepted as a no-op" because staging is the default (Operationally observed).
- `skills/plan-to-implementation-procedure/workflow.md` Step 3 introduces sub-steps 3a to 3d, then says 3b runs once before the row loop and each row applies 3a, 3c, and 3d, so the letter order is not the execution order (Explicit in docs).
- `skills/issue-to-plan/workflow.md` Step 6 tells the executor to "read those rows and judge whether this Plan needs them done first" for an open dependency and then to record `Blocking? = True` when the Plan cannot be implemented before it. No criterion defines "needs them done first" (Explicit in docs).
- `skills/code-implementation/workflow.md` Step 6 asks that edited relative links be valid "where practical", which leaves the decision to the executor (Explicit in docs). Whether a checker already covers relative links is 不明.
- Source: pipeline review of 2026-12-19 in the session chat.

## Problem
An agent that passes `--stage-only` to `close_procedures_batch.py` gets a usage error, one that follows the letters of Step 3 runs 3a before 3b, and two agents can classify the same dependency or link differently. Each outcome costs a retry or an inconsistent Plan.

## Reason for Change
The fixes are small and local, and each removes a place where the written text and the tool or the intended order disagree. They are Medium because they affect AI operation accuracy, not product behavior.

## Implementation Intent
State, for each item, the single action: name which command takes which flag; give the execution order of Step 3 as an ordered list; give the dependency check a decision rule an executor can apply without judgment (for example, the open item changes a file or symbol that one of this Plan's target rows also changes); and replace "where practical" with a checker or an explicit rule. Keep the stop conditions and Blocking semantics as written.

## Target Files or Areas
- `skills/code-implementation/workflow-edge.md`
- `skills/code-implementation/workflow.md`
- `skills/plan-to-implementation-procedure/workflow.md`
- `skills/issue-to-plan/workflow.md`

## Required Changes
- In the batch close instructions, state which command takes `--stage-only` (or remove the flag where it is a no-op) and use the call that `close_procedures_batch.py` actually accepts.
- In Step 3 of `plan-to-implementation-procedure`, add an ordered execution list (3b once, then per row 3a, 3c, 3d) without renaming any heading that another file cites.
- In `issue-to-plan` Step 6, add the criterion for an ordering dependency, keeping `Blocking? = True` when the Plan cannot be implemented first.
- In `code-implementation` Step 6, name the automated link check, or state which links the executor must check, instead of "where practical".

## Constraints
- Do not rename a heading or Step ID cited by another file (`tools/check_skills_references.py` and `tools/check_skills_heading_cycles.py` must stay clean).
- Do not change what a stop condition or `Blocked` outcome means.
- Do not add a new requirement beyond the decision rule for item three; mark it for owner review.

## Acceptance Criteria
- No batch close instruction pairs `--stage-only` with a command that rejects it, verified by running each command's `--help`.
- Step 3 of `plan-to-implementation-procedure` states its execution order as a list.
- The dependency check in `issue-to-plan` Step 6 states a criterion that two executors apply identically to the same Plan.
- No instruction in the four files leaves a validity check to "where practical" or equivalent wording.
- `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/check_skill_size.py`, and `tools/run_validation_gates.py` report no failure.

## Testing Expectations
Not required: workflow text only. Run the checkers above and the `--help` calls named in the criteria.

## Documentation Impact
Yes, limited to the four workflow files.

## Out of Scope
- Changing any tool's options.
- Other uses of "judge" or "relevant" in the workflows, which are not shown to cause a wrong action.
- The pointer wording (`issues/20261219-180134_wfopt001_pointer-lookups.md`).

## Dependencies
- Related to `issues/20261219-180134_wfopt001_pointer-lookups.md` and `issues/20261219-180138_wfopt005_restatement-close-paths.md`, which edit the same files; coordinate the order and re-verify citations after each lands.
- Related to `plans/20261219-082624_wfload001_step0-load-wording.md`, which edits Step 0 of three of these files.

## Unresolved Questions
- What decision rule does the owner want for an ordering dependency? (不明; the example in Implementation Intent is a proposal.)
- Is there an existing checker for relative links in edited documents? (Needs confirmation against `rules/tool-gates.md`.)

## AI Implementation Instruction
Fix each item in its own commit. Quote the exact sentence you replace. Do not touch any sentence that is not one of the four items. Stop and report if a heading needs renaming.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180136
- **Related target files**: `skills/code-implementation/workflow-edge.md`, `skills/code-implementation/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/issue-to-plan/workflow.md`
