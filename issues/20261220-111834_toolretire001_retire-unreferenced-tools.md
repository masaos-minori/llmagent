# Retire the unreferenced one-off tools in approved batches

## Priority
Low

## Summary
50 public scripts under `tools/` are named in none of `skills/`, `rules/`, `routing.md`, `AGENTS.md`, `prompts/`, `templates/`, `docs/`, CI, or the pre-commit configuration. Most were written for one batch of work whose plan is finished. Classify them, and remove the ones the owner approves, following the "Retiring a tool" rule of `rules/pipeline.md`.

## Background
- Measured on 2026-12-20 (`tools/[a-z]*.py`, names matched as whole words; the corpus is the files listed in the Summary): 133 public tools, 50 with no reference in that corpus. About 25 of the 50 have no test (Operationally observed). The per-tool table (name, size, test count, other tools that name it, last commit date, source plan id) was built in the session chat and is to be regenerated in this work, not carried over.
- The rule for retiring a tool already exists: `rules/pipeline.md` "Retiring a tool" (added by `plans/done/20261219-184848_wfopt007_tool-retirement.md`). It requires an owner-approved change that removes the script, its tests, its `tools/TOOL_DESCRIPTIONS.md` row, and any gate or hook mapping together, with evidence of non-use. No tool has been retired under it yet (Operationally observed; the earlier issue `issues/done/20261219-180140_wfopt007_tool-retirement.md` deliberately deleted nothing).
- "Unreferenced" is not "unused": a script can be run through `tools/find_tool.py` or by hand. Usage logs do not exist, so non-use cannot be proven from the repository alone (Needs confirmation per tool).
- Other tools name some of the 50, so a script cannot be removed alone. Examples measured on 2026-12-20:
  - `tools/check_procedures.py` is imported by `tools/_procedure_checks.py`, and `tools/check_procedure_line_citations.py` by `tools/_procedure_checks.py`, `tools/_inprocess_checks.py`, and `tools/check_procedures.py`. Both are live through the procedure-check path and are not candidates.
  - `tools/run_tests_at_ref.py` is used by `tools/compare_test_baseline.py`, `tools/run_tests_isolated.py` by `tools/_validation_gate_toolchain.py`, and `tools/view_docs.py` by `tools/_docs_index.py` and `tools/_docs_markdown.py`. They are not candidates.
  - `tools/normalize_audit_capture_tests.py` is named by `tools/_audit_capture_rules.py`, `tools/_mcp_capture_rules.py`, and `tools/_mcp_capture_shapes.py`, so the audit family must be judged as one unit.
- `tools/check_tool_descriptions_sync.py` says `run_refactor_validation.py` is "referenced by the skills", but the search found no such reference; only the open Plan `plans/20261220-100426_wfopt004_plan-baseline-purpose.md` names it (Operationally observed; the sentence is probably stale).
- Candidate groups, by origin (classification is a proposal; the source plan of a family is taken from its docstring where one is named):
  - Group A, self-contained, no test, source plan finished, no other tool names them: `check_db_config_call_sites` (agentcfg004), `summarize_pytest_failures` (agentcfg004), `check_import_cycles` (sessrev009), `sweep_history_comments` (crawl003), `close_memo3_docs` (mcprev006).
  - Group B, the audit-test conversion family (auditsql003, finished): `apply_audit_test_conversion_loop`, `apply_audit_hand_decisions`, `write_audit_hand_decisions`, `rename_audit_slot_tests`, `normalize_audit_capture_tests`. They name each other, and the `_audit_capture_*` and `_mcp_capture_*` helpers import the last one.
  - Group C, the Phase 4 test-taxonomy family (source plan not identified from the docstrings): `apply_phase4_cycle`, `close_phase4_cycles`, `fix_procedure_records`, `build_taxonomy_records`, `apply_test_taxonomy_markers`, `render_template`. They name each other; `render_template` has tests.
  - Group D, one-off repairs of procedure documents, Plans, memos, and rebases: for example `fix_rebase_conflicts`, `fix_rebase_notes_union`, `apply_procedure_corrections`, `fix_procedure_decision_notes`, `fix_procedure_status_cells`, `replace_procedure_batch_notes`, `set_cycle_rows`, `complete_doc_procedure`, `fix_citation_drift`, `amend_plan_batch`, `remove_memo_lines`, `remove_list_lines`.
  - Group E, general tools that no workflow names (wire or retire): for example `scan_blast_radius`, `scan_reexport_usage`, `scan_import_graph`, `verify_plan_symbol_counts`, `fill_plan_traceability_columns`, `check_procedure_target_existence`, `check_procedure_mutations`, `run_refactor_validation`.

## Problem
Each retained script adds a row to `tools/TOOL_DESCRIPTIONS.md` (224 KB) and a hit to `tools/find_tool.py`, and a script with a generic name can be picked for the wrong job. Scripts written for a finished batch will not run again, and without tests they cannot be kept working, yet nothing marks them as finished.

## Reason for Change
No failure is shown and usage is unproven, so the priority is Low. The inventory otherwise only grows, and the rule added by `wfopt007` stays unused.

## Implementation Intent
Regenerate the inventory first. Then, per group, take one owner decision (retire, keep, or wire into a skill) and apply only the approved ones in separate changes, one group per change, so a wrong removal is one revert. Start with Group A, which has no dependents. For Groups B and C, the whole family goes or stays together. For Group E, decide first whether a workflow step should call the tool; retire only what no step needs.

## Target Files or Areas
- `tools/*.py` named in the groups above (removed only after approval)
- `tests/tools/test_<tool>.py` of each removed tool
- `tools/TOOL_DESCRIPTIONS.md` (one row per removed tool)
- `tools/check_tool_descriptions_sync.py` (the stale `run_refactor_validation.py` reason, if that tool stays)
- the gate or hook mappings that name a removed tool (`tools/_validation_gate_defs.py`, `.pre-commit-config.yaml`); expected to be none, `Needs confirmation`

## Required Changes
- Regenerate the inventory of unreferenced public tools with the evidence the rule asks for: a `git log -S` search for the name, a search of the locations in the Summary, the tools that name it, its tests, and the Plan that created it.
- Correct the grouping where the evidence differs from this issue's proposal, and record each correction.
- Obtain the owner's decision per group (retire, keep, wire).
- For each approved group, remove the scripts, their tests, their description rows, and any mapping together, in one change per group.

## Constraints
- Delete nothing without the owner's approval of that group; the approval is recorded in the change (`rules/pipeline.md` "Retiring a tool").
- A tool named by another tool, a gate, a hook, CI, or an open Plan or procedure is not removed in the same change as its user unless the user is also removed.
- A tool whose non-use cannot be ruled out is kept (`rules/pipeline.md`).
- Remove files with `git rm`; use no recursive or wildcard deletion.
- Do not reference `05_99.md`.

## Acceptance Criteria
- The inventory exists with one row per candidate and the evidence per row.
- Each removed group is gone as a whole: scripts, tests, description rows, and mappings.
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py drift` report no finding after each removal change.
- The fast gate run and `tests/tools` pass after each removal change.
- No remaining file in the repository names a removed tool (a whole-word search outside `issues/done/`, `plans/done/`, and `implementations/done/`).

## Testing Expectations
- After each group, run `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py drift`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, and `uv run pytest tests/tools -n logical`.
- Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; a removal only lowers sizes, and the baseline may be lowered, never raised.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` loses one row per removed tool. A Plan, issue, or procedure that names a removed tool in `plans/done/` or `issues/done/` keeps the name as history; no edit is needed there. Open Plans and procedures that name a removed tool must be checked first (for example `plans/20261220-100426_wfopt004_plan-baseline-purpose.md` names `run_refactor_validation`).

## Out of Scope
- Merging live tools (citation tools, Execution Status writers, `generate_*` batch tools, Markdown heading parsers). That is a separate design issue.
- Splitting the seven oversized tool modules.
- Changing the rule in `rules/pipeline.md` or `AGENTS.md` Global Rule 7, or where one-off scripts should be kept in future.
- Underscore-prefixed helper modules.

## Dependencies
N/A: none

## Unresolved Questions
- Who is the owner that approves a retirement? `Unknown` (the rule says "owner-approved" without a name).
- Was any of the 50 run in the past two weeks (shell history, session logs)? `Unknown`; no usage record exists in the repository.
- Which Plan created the Phase 4 family (Group C)? `Unknown`; the docstrings name none.
- Is the `run_refactor_validation.py` reason in `tools/check_tool_descriptions_sync.py` ("referenced by the skills") stale? `Needs confirmation`.
- Should one-off tools be kept in a separate directory in future? Out of Scope here, but the answer decides whether this issue recurs.

## AI Implementation Instruction
Read `rules/pipeline.md` "Retiring a tool" first. Regenerate the inventory before any removal and treat this issue's grouping as a proposal. Do not delete or edit any tool until the owner has approved its group, and remove one group per change. If a tool is named by a live tool, gate, hook, or open Plan, stop and report it instead of removing it.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-111834
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`, `tools/check_tool_descriptions_sync.py`, `tools/_validation_gate_defs.py`, `rules/pipeline.md`
