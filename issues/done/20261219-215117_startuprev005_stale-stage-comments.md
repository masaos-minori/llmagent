# Fix the stale stage-numbering comments in `startup_validation.py`

## Priority
Low

## Summary
Stage comments in `scripts/agent/startup_validation.py` label stages `1b` and `5b` inside `check_config` while other stages are numbered `1c`, `2`, `4`, `6`; the numbering no longer matches the current stage order after the `check_config` split.

## Background
The `check_config` split is recorded in archived procedures (`implementations/done/20261104-142300_01_scripts_agent_startup_validation.py.md`) (`Confirmed by repository evidence`); the comments kept pre-split numbering (`Explicit in code`).

## Problem
Comments that disagree with the actual pipeline order mislead readers mapping startup stages to documentation (`Explicit in code`, Confidence High).

## Reason for Change
Documentation/code mismatch; low-risk comment-only fix.

## Implementation Intent
Renumber the comments to the current stage order, or drop numbering in favor of stage names.

## Target Files or Areas
- `scripts/agent/startup_validation.py`

## Required Changes
- Reconcile the stage comments with the actual stage order.

## Constraints
Comment-only change per `AGENTS.md` rule 5 unless the owner requests more.

## Acceptance Criteria
- No stage comment number contradicts the pipeline order.

## Testing Expectations
Not required (comment-only).

## Documentation Impact
Startup documentation section names should match the code comments.

## Out of Scope
Any logic change.

## Dependencies
None.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Comment-only edit; do not reorder stages.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215117
- **Related target files**: `scripts/agent/startup_validation.py`
