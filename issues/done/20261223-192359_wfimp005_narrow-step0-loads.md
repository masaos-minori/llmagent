# Load sections instead of whole files in the Step 0 of the pipeline skills

## Priority
Medium

## Summary
The Step 0 of `issue-to-plan`, `plan-to-implementation-procedure`, `code-implementation` and `issue-creator` read whole rule files where a few sections are needed. Name the sections and load them with `view_md_sections.py`.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `issue-to-plan` and `plan-to-implementation-procedure` Step 0 load `rules/workflow-lifecycle.md` in full (10752 bytes) while `code-implementation` reads four sections of it (`Needs confirmation`: reported by a reviewer, not re-read). `code-implementation` Step 0 loads `rules/toolchain.md` in full (18282 bytes) although the test commands it uses are in section 6 (`Operationally observed`: `wc -c`). `skills/issue-creator/SKILL.md` line 29 loads five `skills/DESIGN.md` sections, including "Docs content policy — remove", to draft an issue (`Explicit in code`). The reviewer estimated 80-110K characters read before the first Step (`Needs confirmation`, a character count and not a token count).

## Problem
Each run pays for text it does not use.

## Reason for Change
Pipeline runs repeat for every plan of a batch, so the saving is multiplied.

## Implementation Intent
For each Step 0, list the sections that the Steps use and replace the whole-file load with the section-read command pattern that `issue-creator/SKILL.md` already uses. Measure the bytes read before and after for one skill as a sample.

## Target Files or Areas
- `skills/issue-to-plan/SKILL.md`, `quickref.md`, `workflow.md` (Step 0)
- `skills/plan-to-implementation-procedure/SKILL.md`, `quickref.md`, `workflow.md` (Step 0)
- `skills/code-implementation/SKILL.md`, `workflow.md` (Step 0)
- `skills/issue-creator/SKILL.md` (Required reading)
- `rules/skill-runtime.md` (Pipeline skill loading order)

## Required Changes
- For each skill, trace which sections of each loaded file are cited by the Steps, and name them in Step 0.
- Keep a whole-file load where a skill uses most of the file.
- Record the measured bytes before and after in the commit message.

## Constraints
- A section reference must use the exact heading (exit 1 of `view_md_sections.py` means a heading is missing).
- A rule cited by a Step must still be loaded before that Step.

## Acceptance Criteria
- Step 0 of each listed skill names sections, not whole files, for `rules/workflow-lifecycle.md`, `rules/toolchain.md` and `skills/DESIGN.md`, except where the trace shows most of the file is used.
- `uv run python tools/check_skills_references.py` reports no finding.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The loading text in the four skills and `rules/skill-runtime.md`.

## Out of Scope
- Restructuring `rules/toolchain.md` itself (see issues/20261223-192358_wfimp004_trim-always-loaded-rules.md).
- Deduplicating the Step-loading sentences (see `wfeff007`).

## Dependencies
- `issues/20261223-174406_wfeff007_skill-load-rule-dedup.md` edits the same loading sentences; do it first or in the same pass.
- issues/20261223-192358_wfimp004_trim-always-loaded-rules.md changes which sections exist in `rules/toolchain.md`; do this issue after it.

## Unresolved Questions
- None.

## AI Implementation Instruction
Do not shorten a rule while narrowing a load. Verify each heading with the section-read command before writing it.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `issue-to-plan` and `plan-to-implementation-procedure` load `rules/workflow-lifecycle.md` in full (10752 B).
- Partly wrong: `code-implementation` loads `rules/toolchain.md` at the end of Step 2 and only for a code change, not in Step 0 for every run. `skills/issue-creator/SKILL.md` already loads `skills/DESIGN.md` and `rules/ai-execution.md` by section, and no listed skill loads `skills/DESIGN.md` whole, so those two criteria are already met.
- Remaining work: the lifecycle load of the two pipeline skills, and the `toolchain.md` load after wfimp004 changes its sections.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192359
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/issue-creator/SKILL.md`, `rules/skill-runtime.md`
