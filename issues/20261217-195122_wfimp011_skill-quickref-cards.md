# Add short quick-reference cards for the three pipeline skills and read workflows by step

## Priority
Medium

## Summary
Starting a pipeline skill requires reading about 100 KB of rules, templates and workflow text. Add a short card per skill (commands in order, stop conditions) and load each workflow Step on demand.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. Measured: the three `workflow.md` files are 41 KB (implementation), 40 KB (issue-to-plan) and 34 KB (procedure), plus about 39 KB of edge files; `templates/plan.md` is 14.6 KB and `rules/ai-execution.md` 16.5 KB. Context compaction during the batch dropped the loaded files and they had to be rebuilt from a summary.

## Problem
Most of the loaded text is not needed at each step, and a compaction forces a full reload.

## Reason for Change
Token cost per session start and per recovery after compaction.

## Implementation Intent
One card of at most about 4 KB per skill: the ordered commands, the stop conditions and the prohibitions. The SKILL.md points to the card first and tells the reader to load a workflow Step only when it is reached (using the section reader).

## Target Files or Areas
- `skills/issue-to-plan/`, `skills/plan-to-implementation-procedure/`, `skills/code-implementation/` (new card and SKILL.md edits)
- `rules/skill-runtime.md`, `routing.md` (how skills are loaded)

## Required Changes
- Write the three cards from the existing workflow text without adding rules.
- Add a check that every command named in a card exists as a tool (to prevent drift).
- Update SKILL.md loading instructions.

## Constraints
A card must not contain a rule that is absent from the workflow; the workflow stays the source of truth.

## Acceptance Criteria
- Each card is at most about 4 KB.
- A command named in a card that does not exist makes a check fail.
- A dry run of the pipeline on one plan using only the cards and on-demand steps produces the same documents as before (compare).

## Testing Expectations
The card check as a unit test; one comparative run.

## Documentation Impact
New cards; SKILL.md and routing text.

## Out of Scope
Rewriting the workflows; changing tool behavior.

## Dependencies
- Related: issues/20261217-195120_wfimp009_plan-section-read.md, issues/20261217-195124_wfimp013_workflow-restatement-audit.md.

## Unresolved Questions
- The risk that a card and its workflow diverge: mitigated only by the command-existence check; whether a stronger check is needed is unknown.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195122
- **Related target files**: `skills/issue-to-plan/`, `skills/plan-to-implementation-procedure/`, `skills/code-implementation/` (new card and SKILL.md edits), `rules/skill-runtime.md`, `routing.md` (how skills are loaded)
