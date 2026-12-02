# fix(skills): correct citations to sections that do not exist and resolve scope contradictions in the pipeline instructions

## Priority
Medium

## Summary
Several instructions in the issue -> plan -> implementation pipeline point an AI at a section that does not exist in the cited file, or state a scope that another line of the same file contradicts. Correct each one, and add a narrow, low-noise check so a citation to a section that lives in a different file is caught by the existing reference gate.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02 by reading the cited files):
- `skills/issue-to-plan/SKILL.md` cites `skills/DESIGN.md` for "Analysis-only phase constraint" (Purpose) and for "Tool availability guard" (the Path B tool-availability note). `skills/DESIGN.md` has neither section; both live in `rules/skill-runtime.md`, which the same skill's `workflow.md` Step 0 already names correctly.
- `skills/python-debug-root-cause/workflow.md` (Toolchain fallback) cites `skills/DESIGN.md` "Tool availability guard"; `skills/python-lint-typecheck/workflow.md` cites `rules/skill-runtime.md` and, two sentences later in the same paragraph, `skills/DESIGN.md` for the same section. Both name the wrong file at least once.
- `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, and `prompts/03_implementation.md` each say "see `skills/<skill>/workflow.md` Out of Scope for the full list". None of the three workflow files has an "Out of Scope" heading (they have "Allowed file operations").
- `skills/code-implementation/workflow.md` Step 0 lists `rules/workflow-lifecycle.md` as required reading. Step 7 of the same file states that the rules file "is scoped to `issue-to-plan`/`plan-to-impl-procedure`" and that only Target Validation (Step 1) and the Correction-and-Recheck Cycle Bound apply; yet the same workflow also cites its "Plan Amendment Approval Classes" section, so the stated scope is not the scope actually used.
- The intro of `rules/skill-runtime.md` says the pipeline skills `issue-to-plan` and `plan-to-implementation-procedure` load it at Step 0. `issue-creator`, `python-design`, `python-code-review`, `python-debug-root-cause`, and `python-lint-typecheck` also cite its sections, and `code-implementation` does not load it at Step 0 although its entry prompt cites a section of it.
- The existing gate `tools/check_skills_references.py` verifies only that a referenced file exists. Its docstring records that a general heading-matching check was prototyped and dropped because it produced about 290 mostly false-positive findings on this repository's prose.
- Verified in this investigation with a throwaway script (not committed): the narrower rule "a quoted section name that is a heading of a different file but is not found in the cited file" produced seven hits at five distinct locations, all genuine on manual review (the four `skills/DESIGN.md` citations above and the prompt "Out of Scope" pointer), and no false positive.

## Problem
An AI that follows a citation to a missing section either guesses the rule, skips it, or loads extra files searching for it. A scope statement that contradicts the same file's own citations makes the AI unsure which sections to apply. The reference gate cannot see either defect, so they accumulated through earlier file splits.

## Reason for Change
These are low-cost fixes with a direct effect on how reliably the pipeline is followed, and the same class of defect will recur after the next split of a rules or skill file. Priority Medium: documentation structure that affects AI usability, with no wrong destructive action observed.

## Implementation Intent
- Point each citation at the file that owns the section, and state each shared section's owner once.
- Make the scope statements of `rules/workflow-lifecycle.md` and `rules/skill-runtime.md` match how the skills actually use them.
- Extend the existing reference checker with the narrow wrong-file rule only; do not revive the dropped general heading match.

## Target Files or Areas
- `skills/issue-to-plan/SKILL.md`, `skills/python-debug-root-cause/workflow.md`, `skills/python-lint-typecheck/workflow.md`
- `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`
- `skills/code-implementation/workflow.md`, `rules/workflow-lifecycle.md`, `rules/skill-runtime.md`
- `tools/check_skills_references.py`, its tests under `tests/tools/`, and its row in `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Replace the four `skills/DESIGN.md` citations with `rules/skill-runtime.md`.
- Replace the three "Out of Scope" pointers with the heading that exists (or add the heading once, in the workflow files, if the owner prefers) and keep prompts and workflows consistent.
- Make `skills/code-implementation/workflow.md` Step 0 and Step 7 agree on which sections of `rules/workflow-lifecycle.md` apply, and align the intro of `rules/workflow-lifecycle.md` and `rules/skill-runtime.md` with the actual users.
- Add the wrong-file-citation rule to `tools/check_skills_references.py` with tests that include a true positive (the `skills/DESIGN.md` case) and a negative case (a quoted phrase that is not a heading anywhere).

## Constraints
- No rule text is dropped; only the pointer or the scope statement changes.
- Edits must not raise a size ceiling recorded in `tools/check_skill_size_baseline.txt`; `skills/code-implementation/workflow.md` is at its ceiling, so any edit must be neutral or smaller.
- The tool change follows `routing.md` "Adding a new tool" (ruff, mypy, bandit, a smoke run on real data, `tools/TOOL_DESCRIPTIONS.md` sync).
- Follow `AGENTS.md` Global Rule 5: no unrelated rewriting of these files.

## Acceptance Criteria
- No instruction cites a section that is absent from the cited file (the seven hits are gone).
- `rules/workflow-lifecycle.md` and `skills/code-implementation/workflow.md` state one consistent scope.
- `tools/check_skills_references.py` fails on a reintroduced wrong-file citation and passes on the current tree.
- The checker's false-positive rate on the current tree is zero.

## Testing Expectations
- Unit tests for the new rule in `tests/tools/`, including the negative case.
- `uv run python tools/check_skills_references.py`, `tools/check_skill_size.py`, `tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Updates the listed skill, prompt, and rule files and the tool row. No `docs/` change.

## Out of Scope
- Reducing how much each stage loads (see issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md).
- Restructuring or retiring the entry prompts (see issues/20261202-153149_pipeaudit005_prompts-entry-duplication.md).
- A general heading-level citation check.

## Dependencies
- Blocks issues/20261202-153149_pipeaudit005_prompts-entry-duplication.md (the prompt pointers are fixed here first).
- Related, done: `issues/done/20261127-120111_flowopt013_step0-load-reduction.md` and the `skillsize` issues; re-read the current ceilings before editing.

## Unresolved Questions
- 不明: whether the missing "Out of Scope" pointer is fixed by retargeting the prompts or by adding a short heading to the three workflows (an owner preference; the first is smaller).
- 不明: whether `code-implementation` is meant to read `rules/skill-runtime.md` at Step 0 (its prompt cites a section of it).

## AI Implementation Instruction
- Change only the citations, scope statements, and the checker listed above.
- Verify each cited heading against the target file before editing; do not widen to other files.
- Stop and report if the new rule produces a hit that is not a genuine wrong-file citation.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-153145
- **Related target files**: `skills/issue-to-plan/SKILL.md`, `skills/python-debug-root-cause/workflow.md`, `skills/python-lint-typecheck/workflow.md`, `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`, `skills/code-implementation/workflow.md`, `rules/workflow-lifecycle.md`, `rules/skill-runtime.md`, `tools/check_skills_references.py`
