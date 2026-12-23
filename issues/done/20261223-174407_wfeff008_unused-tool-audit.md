# Audit tools with no references and decide to keep, merge or delete each

## Priority
Low

## Summary
36 non-underscore scripts in `tools/` have no name reference in skills, rules, prompts, templates, `AGENTS.md`, `routing.md`, the config files, or other tools. For each, decide to keep, merge into a related tool, or delete.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). `ls tools/*.py | wc -l` = 169 files; 123 do not start with `_`. A name search (`\b<name>(\.py)?\b`) over the documents above, `.pre-commit-config.yaml`, `pyproject.toml`, `.github/`, and the other tools found 36 with zero references, for example `amend_plan_batch`, `clear_gated_markers`, `fix_rebase_conflicts`, `fix_rebase_notes_union`, `remove_memo_lines`, `set_cycle_rows`, `complete_doc_procedure`, `scan_blast_radius`, `fix_procedure_line_citations`, `fix_procedure_status_cells` (`Operationally observed`; the throwaway script is not kept). Some of them are used: `complete_doc_procedure` appears in 26 files under `plans/`, `issues/` and `implementations/`, so zero references in the checked places does not mean unused. Name prefixes: `check_` 48, `fix_` 10, `generate_` 9, `scan_` 6, `run_` 5.

## Problem
Unused tools cost maintenance (tests, rows in `tools/TOOL_DESCRIPTIONS.md`, lint, size gates) and make `find_tool.py` results noisy.

## Reason for Change
A tool may be a one-off that should have been deleted after use, or an undocumented but needed tool. The current data cannot tell which.

## Implementation Intent
Per tool: count the references in `plans/`, `issues/`, `implementations/` and git history, check its tests, and decide. Merge candidates are the `fix_*` family and the `scan_*` family into one command each with subcommands, only if their call sites can be updated in the same change.

## Target Files or Areas
- `tools/` (the 36 scripts)
- `tools/TOOL_DESCRIPTIONS.md`
- `tests/tools/`
- `rules/tool-gates.md`

## Required Changes
- Produce the evidence table (tool, references by area, last commit date, test file) and the decision for each.
- Delete the tools decided as unused with their tests and descriptions rows.
- File a separate issue for each merge so the merges can be planned and reviewed alone.

## Constraints
Do not delete a tool that a gate, hook, or documented procedure calls. Deletion follows `rules/pipeline.md` tool-removal rules (rows, tests, gate or hook mapping).

## Acceptance Criteria
- The evidence table covers all 36 tools and is attached to the PR.
- Each deleted tool has no remaining reference (`rg -n '<name>'` over the repository returns nothing outside git history).
- `uv run python tools/run_validation_gates.py` passes, including `check_tool_descriptions_sync`.

## Testing Expectations
- Tests of the remaining tools pass; deleted tools' tests are removed in the same change.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows are removed for deleted tools.

## Out of Scope
- Merging tools (separate issues).
- Changing the behavior of tools that are kept.

## Dependencies
N/A: none

## Unresolved Questions
Which of the 36 are needed is unknown. The reference scan did not cover shell history, deploy scripts, or the user's own habits.

## AI Implementation Instruction
Delete nothing without the evidence table. Ask the user before deleting a tool that has a recent commit (under 30 days).

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: 36 of 123 public tools are unreferenced under the stated search. All 36 have a `tools/TOOL_DESCRIPTIONS.md` row.
- Found: 28 of the 36 had a commit in the last 30 days. `rules/pipeline.md` allows retirement only by an owner-approved change and says to keep a tool when use cannot be ruled out.
- Found: `summarize_pytest_failures.py` is in the unreferenced list but is required by the acceptance criteria of wfeff003.
- Decided: this cycle deletes and merges nothing. Deliver the evidence table and decisions; a deletion needs the owner's approval of a named list.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174407
- **Related target files**: tools/, tools/TOOL_DESCRIPTIONS.md, tests/tools/, rules/tool-gates.md
