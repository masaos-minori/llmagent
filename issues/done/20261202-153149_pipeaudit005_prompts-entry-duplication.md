# refactor(prompts): decide the role of the three pipeline entry prompts and remove the text they repeat

## Priority
Low

## Summary
`prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, and `prompts/03_implementation.md` are a second entry point to the same three workflows and mostly repeat pointers and step names that the skills already carry. Decide whether the prompts remain, and either shrink them to one pointer block or retire them, so each fact about a step has one owner.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- The three prompts total about 12.1 KB (6.2, 2.9, 3.1 KB). Each has the same block order: Workflow position, Allowed file operations, Shared Rules, Repository Tool Usage, Out of scope, then Tasks. Most blocks say "see `skills/<skill>/workflow.md` <section>"; the Tasks of `prompts/02` and `prompts/03` are mostly "Follow `workflow.md` Step N in full" for each step.
- The `Shared Rules` blocks repeat the same sentences across prompts, for example the line that lists the topics of `rules/ai-execution.md` and the instruction-precedence sentence (found in all three).
- Each skill's `SKILL.md` has a "Phase overview" table restating every step's name and goal, and the same steps are the headings of `workflow.md`, which is loaded in the same stage. With the prompts, the step list exists in three places.
- `routing.md` ("Workflow files") and `templates/plan.md` reference the prompts by filename; `prompts/05_skills.md` defines a Context Loader Pattern for `skills/` and `routing.md` restructuring that may constrain how the prompts are written.
- Whether users invoke the prompts or the `/skill` form is not recorded in the repository (`不明`).
- Verbatim duplication elsewhere is small (about 2 KB in total across `skills/`, `rules/`, `templates/`, `prompts/01-03`, `AGENTS.md`, `routing.md`), so this issue concerns structure, not copied paragraphs.
- The prompts cite an "Out of Scope" section that does not exist in the workflows; that defect is fixed in issues/20261202-153145_pipeaudit001_skill-citation-integrity.md.

Needs confirmation: whether the Tasks block of `prompts/01_issue-to-plan.md` (about 4.1 KB, larger than the other two) contains rules that the workflow file does not.

## Problem
A change to a step must be made in up to four places (prompt, `SKILL.md` table, `workflow.md` heading, and any pointer), and the copies drift: the dangling "Out of Scope" pointer is one result. Two entry points also mean an AI can load both the prompt and the skill for one cycle.

## Reason for Change
Maintenance cost and a small recurring token cost; no wrong action observed. Priority Low: nothing is broken that issues/20261202-153145_pipeaudit001_skill-citation-integrity.md does not already fix.

## Implementation Intent
- One owner per fact: the workflow file owns the steps; the `SKILL.md` owns purpose and routing; the prompt, if kept, is only an entry pointer.
- Decide first (owner), then change only what that decision requires.

## Target Files or Areas
- `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`
- `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md` (Phase overview tables)
- `routing.md` ("Workflow files" and "Document workflow directories"), `templates/plan.md` and `templates/requirement-traceability.md` (prompt references), `prompts/05_skills.md` (constraints)

## Required Changes
- After the owner's decision, either (a) retire the three prompts and retarget their references to the skills, or (b) reduce each to a short pointer to the matching skill with no repeated block, or (c) keep them unchanged and record why.
- Under (a) or (b): remove the repeated Shared Rules text, and decide whether each `SKILL.md` Phase overview table stays as a one-line index or is removed.
- Update `routing.md`, the template references, and any citation that changes; keep `tools/check_skills_references.py` passing.

## Constraints
- No rule text that exists only in a prompt may be lost; move it into the owning workflow first (verbatim).
- Do not change workflow behavior or step order.
- Respect the Context Loader Pattern of `prompts/05_skills.md` (or update it in the same change if the decision contradicts it).
- Edits must not raise any ceiling in `tools/check_skill_size_baseline.txt`.

## Acceptance Criteria
- Each step's goal appears in one owning file, and the repeated blocks in the three prompts are gone (or the decision to keep them is recorded with its reason).
- Every reference to a prompt in `routing.md` and the templates resolves.
- `tools/check_skills_references.py` and `tools/check_skill_size.py` pass.
- A cycle of each stage started from its remaining entry point completes without loading a second copy of the step list.

## Testing Expectations
- `tools/check_skills_references.py`, `tools/check_skill_size.py`, `tools/check_skills_heading_cycles.py`, `uv run python tools/run_validation_gates.py`.
- A comparison of the Tasks block of `prompts/01_issue-to-plan.md` against `skills/issue-to-plan/workflow.md` showing no rule is only in the prompt.

## Documentation Impact
`routing.md`, the template references, and the skill files; no `docs/` change.

## Out of Scope
- The citation fixes (issues/20261202-153145_pipeaudit001_skill-citation-integrity.md) and the Step 0 load reduction (issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md).
- The other prompts (`04` to `08`) and `prompts/document-sync-governance-review.md`.

## Dependencies
- Depends on issues/20261202-153145_pipeaudit001_skill-citation-integrity.md (the "Out of Scope" pointers are corrected there first).
- Related, done: `issues/done/20261123-155457_skillsize001_compress-skill-workflows.md` and the later `skillsize` issues.

## Unresolved Questions
- 不明: whether the prompts or the `/skill` form is the entry point users and any automation use (owner input; decides between retire, shrink, and keep).
- 不明: whether `prompts/05_skills.md` requires the current block structure.
- 不明: whether the Tasks block of `prompts/01_issue-to-plan.md` holds rules absent from the workflow.

## AI Implementation Instruction
- Do not start until the owner decides retire, shrink, or keep; report the options with the measured sizes and stop.
- Move any prompt-only rule into the workflow verbatim before deleting text.
- Do not edit prompts `04` to `08`.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-153149
- **Related target files**: `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`, `routing.md`, `templates/plan.md`, `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`
