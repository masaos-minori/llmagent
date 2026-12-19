# Replace whole-file reading instructions with targeted lookups in the pipeline workflows

## Priority
Medium

## Summary
Several instructions in the three pipeline workflows can be followed by reading a very large file in full: "see `tools/TOOL_DESCRIPTIONS.md` for usage" and "load `workflow-edge.md` and follow its section". Replace each with a command that returns only what the step needs, so that a literal reading no longer loads the whole file.

## Background
- `tools/TOOL_DESCRIPTIONS.md` was 224,016 B on 2026-12-19. The Toolchain sections of `skills/issue-to-plan/workflow.md` and `skills/plan-to-implementation-procedure/workflow.md` say "see `tools/TOOL_DESCRIPTIONS.md` for usage", and `skills/code-implementation/workflow.md` says "usage: `tools/TOOL_DESCRIPTIONS.md`" for `close-implementation` and `amend_plan.py` (Explicit in docs).
- `uv run python tools/find_tool.py KEYWORD` returns one line per matching tool; its `--format json` output carries `name`, `category`, and a `summary` cut at about 170 characters, so it does not return the full usage text (Operationally observed). The cited tools `close_procedures_batch.py`, `amend_plan.py`, `manage_workitem_stage.py`, and `finalize_plan.py` all answer `--help` (Operationally observed).
- The trigger pointers of the form "load `skills/<skill>/workflow-edge.md` and follow its '<section>' section" appear on seven lines of `skills/issue-to-plan/workflow.md`, eight of `skills/plan-to-implementation-procedure/workflow.md`, and seven of `skills/code-implementation/workflow.md`. The edge files measured 9,236 B, 11,014 B, and 18,101 B (Explicit in docs and by `wc -c`). The pointers do not name a section-read command, although the three `SKILL.md` files and `skills/plan-to-implementation-procedure/workflow.md` Step 2 already use `uv run python tools/view_md_sections.py <file> --section "<heading>"` (Explicit in docs).
- Whether an agent really loads the whole file when it meets either wording is an assumption, not an observation (Needs confirmation).
- Adversarial verification (2026-12-19, after the wfload001 batch landed): the four usage pointers are `skills/issue-to-plan/workflow.md` line 38, `skills/plan-to-implementation-procedure/workflow.md` line 41, and `skills/code-implementation/workflow.md` lines 36 and 62; `skills/issue-to-plan/workflow-edge.md` line 38 names `TOOL_DESCRIPTIONS.md` only to say it must be updated, so it is not a usage pointer. `skills/code-implementation/workflow.md` and `skills/issue-to-plan/workflow.md` name no section-read command, while `skills/issue-to-plan/SKILL.md` names one only for `workflow.md` Steps (Operationally observed). The counts of 7, 8, and 7 are lines that name `workflow-edge.md` and include a table row, so they overstate the number of trigger pointers slightly.
- Source: pipeline review of 2026-12-19 in the session chat; the sizes above were re-measured that day.

## Problem
Read literally, "see TOOL_DESCRIPTIONS.md" costs roughly 56k tokens (assuming 4 bytes per token) for one usage line, and "load the edge file" costs up to the whole edge file for one section. Both defeat the section-at-a-time loading that `quickref.md` was introduced for.

## Reason for Change
The cost is paid on every cycle that reaches a pointer, and the fix is wording only. It is Medium because it affects AI usability and token cost, not correctness.

## Implementation Intent
Give every such pointer the exact command that returns the needed part: a tool's usage comes from `--help` (or `find_tool.py` for discovery), and an edge section comes from `view_md_sections.py` with the section heading. State the command once per file where possible and keep the pointer's trigger condition unchanged. Do not move or rewrite the edge sections.

## Target Files or Areas
- `skills/issue-to-plan/workflow.md`
- `skills/plan-to-implementation-procedure/workflow.md`
- `skills/code-implementation/workflow.md`
- `skills/code-implementation/workflow-edge.md` (only if it holds such a pointer)
- `skills/issue-to-plan/workflow-edge.md` (only if it holds such a pointer)

## Required Changes
- Replace each "for usage see `tools/TOOL_DESCRIPTIONS.md`" with a `--help` or `find_tool.py` instruction for the named tool. Keep the `TOOL_DESCRIPTIONS.md` mention only where the instruction is to update it (tool inventory edits).
- Add the section-read command to each workflow-edge pointer, or state the command once in the file's Toolchain section and make each pointer say "read its '<section>' section with that command".
- Confirm for each edge pointer that the section heading it names exists, so the command resolves (`view_md_sections.py` exits 1 for a missing heading).

## Constraints
- Do not change the trigger condition or the target section of any pointer.
- Do not weaken a MUST or MUST NOT; do not add a new rule.
- Keep each file within its recorded size ceiling in `tools/check_skill_size_baseline.txt` (the Plan `plans/done/20261219-082624_wfload001_step0-load-wording.md` already re-recorded three of those rows when it landed; re-read the current rows before editing).

## Acceptance Criteria
- No sentence in the three workflows tells the reader to read `tools/TOOL_DESCRIPTIONS.md` for a tool's usage.
- Every workflow-edge pointer names a command that reads only the named section, and each command resolves against the current headings.
- `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/check_skill_size.py`, and `tools/run_validation_gates.py` report no failure.

## Testing Expectations
Not required: workflow text only. Run the four checkers above and one `view_md_sections.py` call per changed pointer.

## Documentation Impact
Yes, limited to the three workflow files. State how to look up a tool's usage and how to read an edge section.

## Out of Scope
- Changing `tools/find_tool.py` or `tools/TOOL_DESCRIPTIONS.md`.
- Moving content between a workflow and its edge file.
- The Step 0 read lists (`issues/20261219-180135_wfopt002_step0-load-scope.md`).

## Dependencies
- Related to `plans/done/20261219-082624_wfload001_step0-load-wording.md`: it landed (commit `23e9375d5`) and changed the last clause of Step 0 in the same three workflows; no ordering dependency remains, but line citations here were taken after it landed.
- Related to `issues/20261219-180136_wfopt003_ambiguous-instructions.md` and `issues/20261219-180138_wfopt005_restatement-close-paths.md`, which edit the same files.

## Unresolved Questions
- Does an agent load the whole file for either wording today? (Needs confirmation; the issue assumes it can.)
- Is a `--help` line enough for every cited tool, or does an option table in `TOOL_DESCRIPTIONS.md` carry facts `--help` lacks? (不明; check per tool.)

## AI Implementation Instruction
Change only the pointer sentences. Run `view_md_sections.py` against every heading you cite. If a heading is missing, stop and report it instead of renaming a heading. Do not edit edge-file sections.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180134
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-edge.md`, `skills/issue-to-plan/workflow-edge.md`
