# Keep one canonical statement for rules repeated across skills

## Priority
Low

## Summary
Several rules are restated in two to four skill or rule files: the production-isolation marker filter, the unrelated-failure definition, the gate-tool-first instruction, the `## Improvement feedback` sections, and the toolchain tables of the pipeline skills. Keep one canonical place for each and make the others a one-line pointer.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `rg -c 'production_paths_allowed' skills rules` finds the marker filter in 8 files, including `python-implementation/workflow.md` (7 hits), `python-test-and-fix/workflow.md` (14) and `python-debug-root-cause/workflow.md` (6) (`Operationally observed`). The unrelated-failure rule is defined in `git-commit-and-sync/workflow.md` lines 128-139 and restated in `python-implementation/workflow.md` line 358 (`Explicit in code`). `rg -l '^## Improvement feedback' skills | wc -l` gives 15, and `skills/DESIGN.md` line 31 already defines the section (`Operationally observed`; the DESIGN line is a reviewer report, `Needs confirmation`). The "run the gate tool first" instruction is in `AGENTS.md` item 9, `rules/pipeline.md`, `rules/tool-gates.md` and `rules/toolchain.md` line 28 (reviewer report, `Needs confirmation`). The three pipeline skills carry toolchain tables that repeat `rules/tool-gates.md` (reviewer estimate: about 3 KB each, `Needs confirmation`).

## Problem
Copies drift (the unrelated-failure rule and the marker filter each have variants), and each copy costs tokens in every run that loads the file.

## Reason for Change
Drift among copies of a safety rule is an operation-error risk, not only a size problem.

## Implementation Intent
For each repeated rule, choose the canonical file (a `rules/` file or `skills/DESIGN.md`), keep the full text there and replace the other copies with a one-line reference. Do it one rule per commit so each is reviewable.

## Target Files or Areas
- `skills/python-implementation/workflow.md`, `skills/python-test-and-fix/`, `skills/python-debug-root-cause/workflow.md`, `skills/git-commit-and-sync/`, `skills/python-lint-typecheck/workflow.md`
- `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md` (toolchain tables)
- All 15 `## Improvement feedback` sections under `skills/`
- `AGENTS.md`, `rules/pipeline.md`, `rules/tool-gates.md`, `rules/toolchain.md`

## Required Changes
- Per rule, list every copy with its line, pick the canonical text, and replace the others with a pointer.
- Replace the 15 Improvement feedback sections with one pointer line each, keeping any text that is specific to the skill.
- Re-measure `wc -c` of the touched files and report the saving.

## Constraints
- A copy that carries a skill-specific condition keeps that condition.
- References must resolve (`uv run python tools/check_skills_references.py`).

## Acceptance Criteria
- Each listed rule has one canonical statement; every other copy is a pointer.
- The reference check reports no finding.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py` and `uv run python tools/check_skills_references.py`.

## Documentation Impact
The files in Target Files or Areas.

## Out of Scope
- The three pipeline skills' Step-loading sentences (`wfeff007`).
- Rewording a rule.

## Dependencies
- `issues/20261223-174406_wfeff007_skill-load-rule-dedup.md`: same kind of change; do it first.
- issues/20261223-192357_wfimp003_one-full-suite-command.md and issues/20261223-192358_wfimp004_trim-always-loaded-rules.md change `rules/toolchain.md`; do them first.

## Unresolved Questions
- None.

## AI Implementation Instruction
Do not reword the canonical text. Move or point, one rule at a time, and stop when a copy's meaning differs from the canonical text, to report the difference.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Refuted for `## Improvement feedback`: the 15 sections differ from each other (each names the file of its own skill to update), and `skills/DESIGN.md` requires the section. They are not duplicates.
- Refuted for the toolchain tables: they map Steps of their own skill to tools and do not repeat the changed-file routing of `rules/tool-gates.md`.
- Confirmed: the unrelated-failure rule of `git-commit-and-sync` is restated in `python-implementation` and `python-lint-typecheck`; the marker-filter rationale is repeated in three Python skills (the literal commands must stay literal).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192403
- **Related target files**: `skills/python-implementation/workflow.md`, `skills/python-test-and-fix/workflow.md`, `skills/git-commit-and-sync/workflow.md`, `AGENTS.md`, `rules/tool-gates.md`
