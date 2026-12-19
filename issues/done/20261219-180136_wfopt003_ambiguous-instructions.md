# Remove three ambiguous or stale instructions from the pipeline workflows

## Priority
Medium

## Summary
Three instructions in the pipeline workflows can lead an agent to a wrong action: a stale no-op flag that the batch-close text still instructs next to a tool that rejects it, a dependency check with no criterion, and a link check left to the executor's judgment. Rewrite each so that exactly one action follows.

## Background
- `skills/code-implementation/workflow-edge.md` lines 43 and 85 (Batch mode, plan batch and release unit) say to run Step 7 "with `--stage-only`"; line 43 adds `tools/close_procedures_batch.py` in a parenthesis. `skills/code-implementation/workflow.md` Step 7 says staging is the default and `--stage-only` is "still accepted as a no-op" on `tools/manage_workitem_stage.py close-implementation`; `uv run python tools/close_procedures_batch.py --help` lists no `--stage-only` or `--commit` option (Operationally observed). The flag in the edge text therefore belongs to Step 7's `close-implementation` call and is harmless there, but it is stale, and the parenthesis beside it can be read as attaching it to `close_procedures_batch.py`. Line 189 also refers to "Step 7's `--stage-only`".
- Verified and dropped: `skills/plan-to-implementation-procedure/workflow.md` Step 3 already states its execution order in prose (3b once before the row loop, then 3a, 3c, 3d per row, lines 178 to 180), so no ambiguity remains there (Operationally observed).
- `skills/issue-to-plan/workflow.md` Step 6 tells the executor to "read those rows and judge whether this Plan needs them done first" for an open dependency and then to record `Blocking? = True` when the Plan cannot be implemented before it. No criterion defines "needs them done first" (Explicit in docs).
- `skills/code-implementation/workflow.md` Step 6 (line 467) asks that edited relative links be valid "where practical", which leaves the decision to the executor (Explicit in docs). `rules/tool-gates.md` assigns internal link reachability of `docs/*.md` to `tools/check_docs_structure.py`, so the residual manual scope is links in edited files outside `docs/` (Explicit in docs; the exact residual is 不明).
- Source: pipeline review of 2026-12-19 in the session chat.

## Problem
An agent that reads the batch-close text literally can pass `--stage-only` to `close_procedures_batch.py` and get a usage error, and two agents can classify the same dependency or link differently. Each outcome costs a retry or an inconsistent Plan.

## Reason for Change
The fixes are small and local, and each removes a place where the written text and the tool or the intended order disagree. They are Medium because they affect AI operation accuracy, not product behavior.

## Implementation Intent
State, for each item, the single action: drop the no-op flag from the batch-close text (or name the one command that takes it); give the dependency check a decision rule an executor can apply without judgment (for example, the open item changes a file or symbol that one of this Plan's target rows also changes); and replace "where practical" with a checker or an explicit rule. Keep the stop conditions and Blocking semantics as written.

## Target Files or Areas
- `skills/code-implementation/workflow-edge.md`
- `skills/code-implementation/workflow.md`
- `skills/issue-to-plan/workflow.md`

## Required Changes
- In the batch close instructions (`workflow-edge.md` lines 43, 85, 189), remove the no-op `--stage-only` and make clear that the Step 7 close and `close_procedures_batch.py` are separate calls.
- In `issue-to-plan` Step 6, add the criterion for an ordering dependency, keeping `Blocking? = True` when the Plan cannot be implemented first.
- In `code-implementation` Step 6, name the automated link check (`check_docs_structure.py`) and state which links remain manual, instead of "where practical".

## Constraints
- Do not rename a heading or Step ID cited by another file (`tools/check_skills_references.py` and `tools/check_skills_heading_cycles.py` must stay clean).
- Do not change what a stop condition or `Blocked` outcome means.
- Do not add a new requirement beyond the decision rule for item three; mark it for owner review.

## Acceptance Criteria
- No batch close instruction mentions `--stage-only` beside a command that rejects it, verified by running each command's `--help`.
- The dependency check in `issue-to-plan` Step 6 states a criterion that two executors apply identically to the same Plan.
- No instruction in the files leaves a validity check to "where practical" or equivalent wording.
- `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/check_skill_size.py`, and `tools/run_validation_gates.py` report no failure.

## Testing Expectations
Not required: workflow text only. Run the checkers above and the `--help` calls named in the criteria.

## Documentation Impact
Yes, limited to the three workflow files.

## Out of Scope
- Changing any tool's options.
- Other uses of "judge" or "relevant" in the workflows, which are not shown to cause a wrong action.
- The pointer wording (`issues/20261219-180134_wfopt001_pointer-lookups.md`).

## Dependencies
- Related to `issues/20261219-180134_wfopt001_pointer-lookups.md` and `issues/20261219-180138_wfopt005_restatement-close-paths.md`, which edit the same files; coordinate the order and re-verify citations after each lands.
- Related to `plans/done/20261219-082624_wfload001_step0-load-wording.md`, which landed and edited Step 0 of two of these files; no ordering dependency remains.

## Unresolved Questions
- What decision rule does the owner want for an ordering dependency? (不明; the example in Implementation Intent is a proposal.)
- Which links outside `docs/` need a manual check? (不明.)

## AI Implementation Instruction
Fix each item in its own commit. Do not touch Step 3 of `plan-to-implementation-procedure`. Quote the exact sentence you replace. Do not touch any sentence that is not one of the four items. Stop and report if a heading needs renaming.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180136
- **Related target files**: `skills/code-implementation/workflow-edge.md`, `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`
