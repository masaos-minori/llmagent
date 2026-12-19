# Align Step 0 of the three pipeline workflows with the card-first loading rule

## Priority
Medium

## Summary
Step 0 of `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, and `skills/code-implementation/workflow.md` still lists "this file" among the files to read, while `SKILL.md` of each skill now says to load `quickref.md` first and a `workflow.md` Step only when it is reached. State one loading rule in both places.

## Background
The wfimp011 change added `skills/*/quickref.md` cards and a loading instruction in each `SKILL.md`, in `routing.md`, and in `rules/skill-runtime.md` ("Pipeline skill loading order"). The workflow files were outside that change, so each Step 0 still ends its read list with "`SKILL.md` (this skill), and this file." The new `SKILL.md` paragraph says that loading the card and each Step as reached meets that line, which avoids a contradiction but leaves two statements of one rule.

## Problem
A reader who follows Step 0 literally reads the whole workflow (30 to 41 KB) and defeats the card. `.claude/commands/{issue-to-plan,plan-to-implementation-procedure,code-implementation}.md` and `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md` also name `workflow.md` without mentioning the card; they say "Steps in order", which is compatible, but they never tell the loader to read the card first.

## Reason for Change
One loading rule, stated once and referenced, keeps the saved tokens and removes the need for the equivalence sentence in the three `SKILL.md` files.

## Implementation Intent
Replace "and this file" in each Step 0 with a pointer to `rules/skill-runtime.md` "Pipeline skill loading order", and make the six loader files (three commands, three prompts) name `quickref.md` before `workflow.md`. Keep every rule's meaning; touch no other line.

## Target Files or Areas
- `skills/issue-to-plan/workflow.md`
- `skills/plan-to-implementation-procedure/workflow.md`
- `skills/code-implementation/workflow.md`
- `.claude/commands/issue-to-plan.md`, `.claude/commands/plan-to-implementation-procedure.md`, `.claude/commands/code-implementation.md`
- `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`
- `tools/check_skill_size_baseline.txt` (ceiling rows of the three workflows)

## Required Changes
- Edit the last bullet or sentence of Step 0 in the three workflows.
- Add the card to the six loader files.
- Remove the equivalence sentence from the three `SKILL.md` files once Step 0 states the rule (optional if the owner prefers to keep it).
- Re-record the size ceilings if a workflow shrinks.

## Constraints
- The workflow files are baselined by `tools/check_skill_size.py`; a growth fails the gate until the row is re-recorded.
- `tools/check_skills_references.py` rules for cards (`card-tool-not-in-workflow`) must keep passing.

## Acceptance Criteria
- No Step 0 tells the reader to read the whole workflow file.
- The six loader files name `quickref.md` before `workflow.md`.
- `uv run python tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation-only; the checks above cover references and sizes.

## Documentation Impact
None beyond the files listed; `docs/` does not describe this loading rule.

## Out of Scope
- The content of the cards and of the workflow Steps.
- Other skills.

## Dependencies
N/A: none

## Unresolved Questions
- Whether `.claude/commands/*.md` is a generated file or hand-edited: unknown; confirm before editing.

## AI Implementation Instruction
Edit only the lines named above; do not restate the loading rule, point to `rules/skill-runtime.md`.

## Traceability
- **Workflow phase**: manually filed
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261218-131115_wfimp011_skill-quickref-cards.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261218-151609
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`
