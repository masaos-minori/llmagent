# Record the search behind each issue claim

## Priority
Low

## Summary
Require issues to state the command that supports a claim about current source.

## Background
Found in a 2026-12-22 review of one week of the issue, plan, and implementation flow (two session logs from that day, plus git history and work items).

- `Operationally observed`: the plan stage found a wrong line reference, a search that missed a third copy, four missed places in a skill file, and a dependency that was already completed.
- `Explicit in docs`: the `skills/issue-creator` batch mode records commands as session notes that are never written to a file.

## Problem
The next stage cannot tell how wide the original search was, and repeats it from the start.

## Reason for Change
The information is available at issue creation and is discarded.

## Implementation Intent
Keep the supporting command next to the claim so the plan stage can rerun and widen it.

## Target Files or Areas
- `skills/issue-creator/workflow.md`
- `templates/issue.md`

## Required Changes
- State that a claim of completeness, a count, or a line reference cites its command.

## Constraints
- Do not require a command for a plain requirement or a user request.

## Acceptance Criteria
- The workflow and template state the rule.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill and template files only.

## Out of Scope
- A checker that enforces the rule.

## Dependencies
N/A: none

## Unresolved Questions
- N/A: none

## AI Implementation Instruction
- Keep the rule to one or two sentences.

## Verification Results
Checked on 2026-12-22 at `f922e82e1`.

- `Explicit in docs`: `skills/issue-creator/workflow.md` Batch mode already asks a draft Background to cite evidence (path and symbol, or command). Outside batch mode nothing asks for the command.
- `Explicit in docs`: that file has 0 B of size headroom, so a change there must not add bytes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-225616
- **Related target files**: `skills/issue-creator/workflow.md`, `templates/issue.md`
