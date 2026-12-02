# refactor(skills): load only the sections of shared rules and DESIGN.md that each pipeline stage uses

## Priority
Low

## Summary
Each pipeline stage loads whole shared files (`skills/DESIGN.md`, `rules/ai-execution.md`, `rules/workflow-lifecycle.md`) at Step 0 although the stage names only a few sections of them. Measure the loaded-versus-used share per stage, then reduce the unused part by one of the approaches below, keeping every rule reachable.

## Background
Evidence (Explicit in code, measured 2026-12-02 by summing the files named in each Step 0 list; bytes):
- `issue-creator` required reading about 91.5 KB: its own files 32.2 KB, `skills/DESIGN.md` 15.1 KB, `rules/ai-execution.md` 16.5 KB, `rules/skill-runtime.md` 4.0 KB, `templates/issue.md` 4.6 KB, `rules/filename-collision.md` 0.9 KB, plus the always-loaded `CLAUDE.md`, `AGENTS.md`, `routing.md` (18.3 KB).
- `issue-to-plan` about 102.6 KB (124.4 KB when a Plan is generated and the plan templates load), `plan-to-implementation-procedure` about 116.7 KB, `code-implementation` about 122.7 KB (plus about 27.5 KB for the three Python skill `SKILL.md` files on code changes). `tools/check_skill_size_baseline.txt` records a larger per-invocation figure for 2026-11-23 because it counts more files; the two figures were not reconciled.
- `skills/issue-creator/SKILL.md` names five sections of `skills/DESIGN.md` (Evidence labels, Confidence levels, No secrets in output, Avoid implementation-reference duplication, Docs content policy — remove) totaling about 3.3 KB of 15.1 KB, and two sections of `rules/ai-execution.md` (Sequential Target Processing, Repository Tool Usage) totaling about 4.2 KB of 16.5 KB.
- `skills/code-implementation/workflow.md` cites three sections of `rules/workflow-lifecycle.md` (Target Validation, Plan Amendment Approval Classes, Correction-and-Recheck Cycle Bound); about 2 to 3 KB of 11.3 KB. The sections specific to `issue-to-plan` ("Initial validation", about 1.9 KB) and to `plan-to-implementation-procedure` ("Revalidation", about 1.0 KB) are loaded by every stage.
- Sections of `rules/ai-execution.md` that no pipeline skill cites by name (Context Efficiency, Precedence order, Resolving and reporting contradictions, Step-Level Failure Triage, Generation Output Limits, Reasoning and Output, Command Results) total about 5 KB; being uncited does not prove they are unneeded.
- Verbatim duplication across `skills/`, `rules/`, `templates/`, `prompts/01-03`, `AGENTS.md`, and `routing.md` is small: ten repeated chunks of at least 90 characters, about 2 KB in total, after the recent consolidation commits. The remaining cost is whole-file loading, not repeated text.
- `issues/done/20261127-120111_flowopt013_step0-load-reduction.md` measured trigger frequency for the sections of the three workflow files and moved about 1.5 KB; it did not examine the shared files loaded whole.

## Problem
Tokens are spent on every cycle of every stage for text the stage does not use, and the cost is largest for `issue-creator`: about 24 KB of the 31.6 KB that `skills/DESIGN.md` and `rules/ai-execution.md` add to its required reading is in sections it does not name. The saving cannot come from rewording; it requires deciding how a stage reads part of a file.

## Reason for Change
Input tokens on every cycle, with no correctness change. Priority Low: cost only, and a previous owner-approved pass already concluded most workflow sections leave no usage trace.

## Implementation Intent
- Measure first (per stage: bytes loaded, bytes in cited sections), then choose one approach and apply it only to the shared files:
  - (a) name the section in Step 0 and read only it (an extra lookup per section; fragile if headings move);
  - (b) split a shared file into stage-specific files with a pointer in the remaining file (the existing edge-file pattern);
  - (c) keep as is where the measured saving is small.
- Keep every rule reachable by citation; no rule text is lost.

## Target Files or Areas
- `skills/issue-creator/SKILL.md` (Required reading), `skills/code-implementation/workflow.md` (Step 0), `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md` (Step 0 lists)
- `skills/DESIGN.md`, `rules/ai-execution.md`, `rules/workflow-lifecycle.md`
- `tools/check_skill_size_baseline.txt`, `tools/check_skills_references.py`

## Required Changes
- Record the per-stage measurement (loaded bytes, used-section bytes) in the change description, from the Step 0 lists.
- Apply the chosen approach to the shared files whose used share is lowest (`skills/DESIGN.md` for `issue-creator` first).
- Update every Step 0 list and citation that changes; lower the baseline ceilings with `tools/check_skill_size.py --update-baseline` only after the change.

## Constraints
- No rule text is dropped or reworded; moves are verbatim and compared after whitespace normalization.
- The change must not add a tool call per cycle that costs more time than the tokens it saves; state the trade-off in the change.
- Do not alter `rules/ai-execution.md` sections no skill cites unless the measurement shows they are unused by every stage.
- Follow `AGENTS.md` Global Rule 5.

## Acceptance Criteria
- The measurement and the chosen approach are recorded.
- Each changed stage loads fewer bytes at Step 0 than before, and the listed sections remain citable.
- `tools/check_skills_references.py` and `tools/check_skill_size.py` pass, and the ceilings are lower.
- A cycle of each affected stage run end to end on a real item still finds every rule it cites.

## Testing Expectations
- `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `uv run python tools/run_validation_gates.py`.
- A whitespace-normalized comparison of each moved section with its original.

## Documentation Impact
The listed skill and rule files and the baseline header; no `docs/` change.

## Out of Scope
- Moving sections of the three workflow files (covered by `flowopt013`).
- Rewording rules, changing workflow steps, or the entry-prompt structure (issues/20261202-153149_pipeaudit005_prompts-entry-duplication.md).
- Fixing citation defects (issues/20261202-153145_pipeaudit001_skill-citation-integrity.md).

## Dependencies
- Depends on issues/20261202-153145_pipeaudit001_skill-citation-integrity.md for the settled scope of `rules/workflow-lifecycle.md` for `code-implementation`.
- Related, done: `issues/done/20261127-120111_flowopt013_step0-load-reduction.md` and the `skillsize001` to `skillsize003` issues.

## Unresolved Questions
- 不明: which approach (a), (b), or (c) the owner accepts; (a) depends on how reliably a section can be read by heading, and (b) adds files.
- 不明: whether the `rules/ai-execution.md` sections that no pipeline skill cites are used by other skills or by instruction-precedence conflicts.
- 不明: how the per-invocation figure in the baseline header was computed, so that the new measurement is comparable.

## AI Implementation Instruction
- Measure before moving anything; stop and report if the measurement shows a saving too small to justify the lookup cost.
- Move text verbatim and keep headings so citations still resolve.
- Do not touch the three workflow files' step content.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-153148
- **Related target files**: `skills/issue-creator/SKILL.md`, `skills/code-implementation/workflow.md`, `skills/DESIGN.md`, `rules/ai-execution.md`, `rules/workflow-lifecycle.md`, `tools/check_skill_size_baseline.txt`
