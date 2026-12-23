# Split the large workflow.md files by on-demand Steps

## Priority
Low

## Summary
Six `workflow.md` files over 20 KB are loaded in full although some of their Steps apply only on a minority of runs. Move the conditional Steps to a `workflow-edge.md`, as `skills/code-implementation/` and `skills/issue-to-plan/` already do.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `wc -c skills/*/workflow.md` gives python-implementation 24926, python-test-and-fix 27652, git-commit-and-sync 22858, python-documentation 25145, issue-creator 22827 and python-debug-root-cause 30707 bytes (`Operationally observed`). A reviewer reported that python-implementation Phases 6-8 and 10-12 are skipped on the Fast path, python-test-and-fix Steps 3-9 are conditional by Path, git-commit-and-sync's rebase and pre-push recheck (about 100 lines) apply only when histories diverged, and python-documentation's ten phases repeat one Goal/Do/Gate skeleton (`Needs confirmation`: from partial reading; the issue-creator Step 10.2 duplication of `templates/issue.md` was not checked). `python-test-and-fix` `workflow.md` lines 296-330 carry dated measurements (`Needs confirmation`).

## Problem
Every run loads the rare branches too.

## Reason for Change
The pipeline skills already use the on-demand pattern; the other large workflows pay full price on every run.

## Implementation Intent
Per file, trace which Steps each Path or branch uses, move the conditional Steps verbatim to `workflow-edge.md`, and write the trigger in the place the Step used to be, following the existing pattern. Start with the one with the clearest minority branch (git-commit-and-sync).

## Target Files or Areas
- `skills/python-implementation/workflow.md`, `skills/python-test-and-fix/workflow.md`, `skills/git-commit-and-sync/workflow.md`, `skills/python-documentation/workflow.md`, `skills/issue-creator/workflow.md`, `skills/python-debug-root-cause/workflow.md`
- `routing.md` (if the load list changes)
- `tools/check_skill_size.py` baseline (`tools/check_skill_size_baseline.txt`)

## Required Changes
- For each file, list the Steps and their trigger conditions, and choose what moves; record skipped files with the reason.
- Move Steps verbatim and add the trigger sentence.
- Update the skill size baseline.

## Constraints
- A Step needed by the common path stays in `workflow.md`.
- The text of moved Steps is unchanged.

## Acceptance Criteria
- Each moved Step has a trigger in `workflow.md`.
- `uv run python tools/check_skill_size.py` and `uv run python tools/check_skills_references.py` report no finding.
- The byte count of each `workflow.md` is reported before and after.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The six skills and the size baseline.

## Out of Scope
- Rewording any Step.
- The three pipeline skills.

## Dependencies
- issues/20261223-192403_wfimp009_skill-text-duplication.md removes duplicated text from the same files; do it first, to avoid moving text that will be deleted.

## Unresolved Questions
- Which Steps are conditional in each file: `Needs confirmation`; settled by the first Required Change.

## AI Implementation Instruction
Do one skill per commit. Move text verbatim; if a Step's trigger is unclear, leave it in place and report.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: all six files exceed both the 20480 B size limit (baselined) and the 400-line trigger of the `skills/DESIGN.md` File Split Rule.
- Wrong for `git-commit-and-sync`: the pre-push recheck runs on every path that reaches Phase 8, so only the Rebase subsection is conditional.
- `python-test-and-fix`: Step 3 runs on three of four Paths and Step 4 on two, so neither is a minority branch; only Step 8 is rare.
- `python-documentation`: scoped mode, the mode a pipeline cycle uses, skips Phases 3, 6 and 7. This is the largest clear saving.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192408
- **Related target files**: `skills/git-commit-and-sync/workflow.md`, `skills/python-implementation/workflow.md`, `skills/python-test-and-fix/workflow.md`, `skills/python-documentation/workflow.md`, `skills/issue-creator/workflow.md`, `skills/python-debug-root-cause/workflow.md`
