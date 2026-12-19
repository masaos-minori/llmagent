## Goal
Give the open-dependency check of Step 6 a decision rule that two executors apply identically (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the sentence `(read those rows and judge whether this Plan needs them done first)` of Step 6. Out of scope: the `Blocking?` semantics, the `Needs confirmation` case, and every other line of the file.

## Assumptions
- The rule is the Plan's proposal and is flagged for owner review (Plan `UNK-01`); the recommended default is adopted here: an open dependency is needed first when one of its open rows changes a file in this Plan's `Implementation Target Files` or a symbol or contract a target row depends on.
- Plan Step 8b overlap judgment: sequencing only; the Plans for pointer wording and restatement edit Step 10 and the pointer lines, not Step 6's dependency sentence.

## Design decisions
- State the rule as a file-or-contract test, which is checkable against the Plan's own target-file list.
- Keep the `Blocking? = True` meaning (the Plan cannot be implemented before the dependency) unchanged.

## Alternatives considered
N/A: a fix-order table or a score; rejected as heavier than one sentence and not requested by the Issue.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
Replace the one parenthetical in Step 6 and re-read the surrounding sentence so it still parses.

### Method
Locate the text with `rg -n "judge whether" skills/issue-to-plan/workflow.md`, edit by exact replacement, then measure the size with `wc -c`.

### Details
Replace `(read those rows and judge whether this Plan needs them done first)` by `(read those rows; this Plan needs them first when one of them changes a file in its `Implementation Target Files` or a symbol or contract a target row depends on)`. The next sentence (`Record an open dependency as an Unknown with `Blocking? = True` when this Plan cannot be implemented before it`) stays as is. The line is 436 at plan time. The file grows by about 100 B; the ceiling row is re-recorded by the baseline procedure of this Plan.

## Compatibility considerations
N/A: wording only; existing Plans keep their recorded `Blocking?` values.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "judge whether" skills/issue-to-plan/workflow.md` returns no line.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/check_skill_size.py` reports the growth against the recorded row; it is cleared by the baseline procedure.
- `uv run python tools/run_validation_gates.py` exits 0 after the baseline row is re-recorded.

## Completion criteria
- Step 6 states the file-or-contract criterion.
- `Blocking?` semantics and the unreadable-dependency case are unchanged.
- The measured size is recorded for the baseline procedure.

## Out of Scope
- Other uses of `judge` or `relevant` in the workflows.
- The Step 10 and pointer wording owned by sibling Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the open-dependency parenthetical in Step 6 with the file-or-contract criterion | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` and record the measured file size | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (a criterion for an open ordering dependency)
- **Source issue**: issues/20261219-180136_wfopt003_ambiguous-instructions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-183938_wfopt003_ambiguous-instructions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190026
- **Related target files**: `skills/issue-to-plan/workflow.md`
