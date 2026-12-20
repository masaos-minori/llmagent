# Decide the purpose of the radon, vulture, and bandit baseline in issue-to-plan Step 5

## Priority
Medium

## Summary
`issue-to-plan` Step 5 requires a "validation quality baseline" (radon, vulture, bandit, and the diff-cover number) for every Plan with a Python target, but no field of the Plan records it and no later pipeline phase reads it. Decide with the owner whether the baseline has a purpose; then either define where it is recorded and who reads it, or remove the radon, vulture, and bandit runs from Step 5.

## Background
- `skills/issue-to-plan/workflow.md` Step 5, "Validation quality analysis (baseline — run regardless of Path A/B)", runs `radon cc`, `vulture`, and `bandit` per Python target under `scripts/` or `tools/` and records `N/A: no Python target` otherwise. `skills/issue-to-plan/quickref.md` repeats it as step 5 (Explicit in docs).
- `templates/plan.md` has no field for this baseline: the only "baseline" in it concerns checker size-ceiling files. `skills/plan-to-implementation-procedure/` and `skills/code-implementation/` do not mention radon or vulture. The remaining readers of the tools are `skills/issue-to-plan/workflow-path-b.md` (analysis dimensions), `skills/python-refactoring/`, `rules/toolchain.md`, `rules/toolchain-extras.md`, and `rules/coding.md` (Operationally observed by grep over `skills/`, `rules/`, and `templates/`).
- The step also says to record the current diff-cover number and to include raising it to the `rules/toolchain.md` threshold in the Plan; the recording destination is not named either (Explicit in docs).
- Adversarial verification (2026-12-19): `skills/code-implementation/workflow.md` mentions `bandit` only as a Step 3e security gate (lines 32 and 377), not as the baseline; no pipeline phase after `issue-to-plan` reads a baseline from a Plan (Operationally observed).
- Source: pipeline review of 2026-12-19 in the session chat.

## Problem
Each Plan with a Python target runs three tools whose output has no defined destination or consumer. An executor must invent where to write the result, or skips it, and either way time and tokens are spent. It is 不明 whether the owner reads these numbers when reviewing a Plan.

## Reason for Change
The step is paid on every Plan with a Python target, and its purpose is not written down anywhere. Defining or removing it is a small change, so it is Medium because it affects ambiguity and wasted work, not correctness.

## Implementation Intent
Ask the owner whether the baseline informs any decision. If yes, name the Plan field that holds it and the later step that reads it, and add that field to `templates/plan.md`. If no, remove the radon, vulture, and bandit runs from Step 5 and the card, and keep the diff-cover threshold requirement, which a later phase enforces. Do not touch `workflow-path-b.md`'s analysis use of radon.

## Target Files or Areas
- `skills/issue-to-plan/workflow.md`
- `skills/issue-to-plan/quickref.md`
- `skills/issue-to-plan/SKILL.md`
- `templates/plan.md` (only if the baseline is kept)
- `tools/check_workitem_structure.py` and its tests (only if a new Plan field must be checked)

## Required Changes
- Record the owner's decision (keep or remove) in the issue's follow-up Plan.
- If kept: add the Plan field and a Step 5 sentence naming where the result goes and which later step uses it.
- If removed: delete the three command lines, the `<scope>` sentence, and the baseline mentions in the card and `SKILL.md`, leaving the diff-cover sentence.

## Constraints
- The diff-cover threshold requirement (Plan MUST include raising it) stays.
- Do not change `workflow-path-b.md` or `python-refactoring`.
- A new template field must not break existing Plans; apply the structure checker to the archived Plans before merging.

## Acceptance Criteria
- Step 5 either records the baseline in a named Plan field that a named later step reads, or contains no radon, vulture, or bandit baseline command.
- The card, `SKILL.md`, and `workflow.md` agree with each other and with `templates/plan.md`.
- `uv run python tools/check_skills_references.py`, `tools/check_skill_size.py`, `tools/check_workitem_structure.py`, and `tools/run_validation_gates.py` report no failure.

## Testing Expectations
Not required if the baseline is removed (instruction text only). If a field is added, extend the structure checker's tests so that a Plan with and without the field behaves as decided.

## Documentation Impact
Yes. `skills/issue-to-plan/` and, if kept, `templates/plan.md` state the purpose, destination, and reader of the baseline.

## Out of Scope
- The diff-cover threshold itself.
- Changing radon, vulture, or bandit configuration.
- Path B's analysis commands.

## Dependencies
N/A: none. No open issue or Plan covers the baseline.

## Unresolved Questions
- Does the owner use the baseline numbers in review or later phases? (不明; it decides keep or remove.)
- Does any tool or hook read a baseline from a Plan file? (Needs confirmation by a search of `tools/` and tests.)

## AI Implementation Instruction
Do not edit before the owner's decision is recorded. Keep the change to the files listed. If removal is chosen, do not remove any other command from Step 5.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180137
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/quickref.md`, `skills/issue-to-plan/SKILL.md`, `templates/plan.md`
