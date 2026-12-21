# propose_step_mapping classifies deletion steps as unknown and reports false Plan Gap candidates

## Priority
Medium

## Summary
`tools/propose_step_mapping.py` decides from the first word of each checklist item whether a Plan step modifies or only checks. Items that open with a deletion command in backticks, or with words such as retire, present, or ask, are not recognized, so a Plan that deletes files gets `uncertain` steps and a "Plan Gap candidate" for every deleted file. The outcome is a mapping proposal that is correct for deletion Plans.

## Background
- The tool implements the Step 4 mapping rule of `skills/plan-to-implementation-procedure/workflow.md` (a step maps to a procedure only when it modifies a cited file).
- Observed on 2026-12-20 on `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md`: all three steps were `uncertain`, and the tool printed nine lines "Plan Gap candidate: no Implementation step modifies ..." for the eight deleted scripts and the description file. The Plan was correct; the executor decided the mapping by hand.
- Fact: the Plan's target rows mark a deletion with a Change Responsibility cell that starts with `Delete:`; `TargetRow` in `tools/_workitem_markdown.py:75` carries that cell as `responsibility`.

## Problem
Fact (`tools/propose_step_mapping.py`):
- `_words` removes backticked text before reading the first word, so an item written as a backticked `git rm` command followed by "the six scripts" starts with the word "the", which is in neither verb list.
- `MODIFY_VERBS` (line 65 onward) has remove, delete, and drop, but not retire. `CHECK_VERBS` (line 49) has run, confirm, verify and similar, but not present, ask, or re-run (the word pattern splits "re-run" into "re").
- Items that match neither list are `unknown`, and `classify` (line 214 onward) returns `uncertain` for any step that mixes kinds, so one unrecognized item makes the whole step uncertain.
- The gap list is built from the mapping, so a file deleted by an `uncertain` step is also listed as having no modifying step.

## Reason for Change
The false gaps can lead an executor to add procedures or Plan steps that are not needed, or to distrust the whole proposal. Deletion Plans are a recurring kind (the tool retirement Plans of 2026-12-13 and 2026-12-20).

## Implementation Intent
Use the structured data that already exists before guessing from words: a cited file whose target row responsibility starts with `Delete:` is modified by any step that cites it. Extend the word lists for the plain-text cases that remain.

## Target Files or Areas
- `tools/propose_step_mapping.py`
- `tests/tools/test_propose_step_mapping.py`
- Unknown: whether `skills/plan-to-implementation-procedure/workflow.md` needs a sentence about deletion rows.

## Required Changes
- Let a step that cites a `Delete:` row count as modifying that file, in the verdict and in the gap list.
- Add the missing verbs (at least retire; decide for present, ask, re-run) to the right list, with a test for each.
- Keep `uncertain` for items that really mix check and modify wording.
- Add a regression test from the toolretire001 Plan shape (a deletion Plan with three phases).

## Constraints
- The verdict vocabulary (`mapped`, `unmapped`, `uncertain`) and the exit codes stay as documented in the module docstring.
- Must not turn a check-only step into `mapped`.

## Acceptance Criteria
- Running the tool on `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` gives no `uncertain` step and no gap line for a deleted file.
- Existing tests pass; the new tests fail on the old code.

## Testing Expectations
- Unit tests in `tests/tools/test_propose_step_mapping.py`; `ruff`, `mypy` on the tool.
- One manual run on two other archived Plans to confirm the verdicts are unchanged.

## Documentation Impact
Possibly one sentence in the Step 4 mapping rule; confirm in the Plan step.

## Out of Scope
- Changing the mapping rule itself.
- The gate gap for deletions in `run_validation_gates.py` (issue `gatesdel001`).

## Dependencies
- Related: `issues/20261220-122354_gatesdel001_gates-skip-deletions.md` (same class of problem, different tool).

## Unresolved Questions
- Unknown: how many archived Plans give a different verdict after the change (to be measured with the manual run).

## AI Implementation Instruction
Measure the verdicts of all archived Plans before and after, and report any that change. Do not edit the Plans.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-122354
- **Related target files**: `tools/propose_step_mapping.py`, `tests/tools/test_propose_step_mapping.py`
