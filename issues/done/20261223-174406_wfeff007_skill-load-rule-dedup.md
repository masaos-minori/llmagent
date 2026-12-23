# Move the repeated Step-loading rule of the three pipeline skills to one place

## Priority
Low

## Summary
The sentences that tell the AI to load a Step on demand and to read `workflow-edge.md` the same way are repeated in the `SKILL.md` and `quickref.md` of `issue-to-plan`, `plan-to-implementation-procedure` and `code-implementation`. State them once in `rules/skill-runtime.md` and refer to them.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). A scan of `skills/`, `rules/`, `prompts/`, `templates/`, `AGENTS.md` and `routing.md` found only 5 sentences of 90 characters or more that appear in two or more files (about 740 characters), so duplication by exact text is small. The largest is "Load a Step only when it is reached, with the section-read command that `SKILL.md` names (the exact heading of the Step)." in three files (`Operationally observed`; the scan was a throwaway script, so the reproduction command is `Needs confirmation`). Paraphrased duplication was not measured.

## Problem
The saving by exact duplicates is small and not worth a risky edit. The value is in removing wording drift between three copies that must say the same thing.

## Reason for Change
Three copies of a loading rule can diverge and give an AI two instructions.

## Implementation Intent
Keep the rule in `rules/skill-runtime.md` (Pipeline skill loading order) and replace the copies with a one-line reference. Do this only if a paraphrase scan finds more duplicated rules, otherwise record the result and close the issue.

## Target Files or Areas
- `skills/issue-to-plan/SKILL.md` and `quickref.md`
- `skills/plan-to-implementation-procedure/SKILL.md` and `quickref.md`
- `skills/code-implementation/SKILL.md` and `quickref.md`
- `rules/skill-runtime.md`

## Required Changes
- Write a repeatable scan command (script or `rg` pipeline) for exact and near duplicates and store its result in the issue's PR.
- Replace the verified duplicates with references.
- Run `check_skill_size` and the skills reference checks.

## Constraints
Do not remove a rule that only one skill needs. Do not shorten a rule so that its MUST/MUST NOT strength changes.

## Acceptance Criteria
- The scan command and its result before and after are recorded.
- No sentence of 90 characters or more is repeated in 3 or more files.
- `uv run python tools/run_validation_gates.py` passes, including `check_skills_references` and `check_skill_size`.

## Testing Expectations
- Gates above.
- A manual read-through of one skill start-up path (Step 0) to confirm the references resolve.

## Documentation Impact
The skills and rules above change; no `docs/` change.

## Out of Scope
- Rewording rules for style.
- Changing the pipeline loading order.

## Dependencies
N/A: none

## Unresolved Questions
Whether paraphrased duplicates exist between `rules/tool-gates.md`, `rules/toolchain.md`, `rules/toolchain-extras.md` and `rules/ai-execution.md` is unknown; this issue covers the scan and, if found, the removal.

## AI Implementation Instruction
Reference, do not delete, unless the rule is a verbatim copy. Keep the loading order unchanged.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Scan run: 7 exact sentences of 90 characters or more appear in 3 or more files, and 21 near-duplicate clusters (token overlap 0.6), so the condition to proceed is met.
- Corrected: the exact duplicates include `prompts/`, the `workflow-edge.md` headers, and the three `workflow.md` files, which are outside the listed targets.
- Decided: remove the loading-rule copies from the three pipeline skills (`SKILL.md`, `quickref.md`, `workflow.md`). File headers that describe their own file stay. The acceptance criterion is limited to loading-rule sentences.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174406
- **Related target files**: skills/issue-to-plan/SKILL.md` and `quickref.md, skills/plan-to-implementation-procedure/SKILL.md` and `quickref.md, skills/code-implementation/SKILL.md` and `quickref.md, rules/skill-runtime.md
