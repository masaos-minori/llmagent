# Triage the kept procedure-cycle aids that overlap a live tool or serve a closed work list

## Priority
Low

## Summary
Decision `D5` of the tool triage kept 13 unreferenced procedure-cycle tools "without wiring any of them". Re-checked on 2026-12-20, one of them reports the same condition as a live tool that does more, and two are written for a specific work list or plan. This issue triages those three and records a reason for each outcome. It does not revisit the other kept tools.

## Background
- `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` decision `D5` kept the 13; `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` kept them again and retired eight other tools.
- Facts:
  - `tools/check_procedure_target_existence.py` prints, per implementation procedure, whether the declared target file and companion test files exist. On `implementations/done/20261220-113807_01_tools_close_memo3_docs.py.md` it printed "exists=False claimed_new=False MISMATCH" for the deleted script; `tools/detect_stale_references.py` on the same document reported `source_missing: Source file does not exist: tools/close_memo3_docs.py`. `detect_stale_references.py` also checks symbols, imports, and line ranges and is run by the skills; the existence tool has no test and no caller. Its output line also lacks a separator between the label and the path (target plus the path without a space).
  - `tools/remove_list_lines.py` is documented around a running work list named memo3.md; no such file is in the repository (the root has memo-doc.md, memo-etc.md, memo-issue.md). The tool itself is generic (it removes entry lines from a Markdown list), so it is a candidate to keep with a generic description.
  - `tools/set_cycle_rows.py` records the steps of one implementation cycle "for one plan" and looks for the Plan file by name in the plan directories. Whether that plan is finished is unknown.
- Fact: `tools/fix_procedure_status_cells.py` was also checked: the `status-value` finding it repairs is still produced (`tools/_workitem_status_check.py:35`), so it stays kept.

## Problem
Keeping tools without a reason that matches the repository makes the inventory noisier each time it is run (the triage and the two retirement Plans each examined them again). For the existence tool there is a live tool that already gives the same result.

## Reason for Change
A recorded decision per tool ends the repeated re-examination in the `Tool lifecycle` inventory.

## Implementation Intent
Per tool, decide and record:
- `check_procedure_target_existence.py`: retire it if the maintainer agrees it adds nothing beyond `detect_stale_references.py`, or keep it with the one thing it adds (a per-claim listing, which is read-only and has no gate).
- `remove_list_lines.py`: keep, with a description that does not depend on the closed work list.
- `set_cycle_rows.py`: decide after the plan it was written for is identified.

## Target Files or Areas
- `tools/check_procedure_target_existence.py`, `tools/remove_list_lines.py`, `tools/set_cycle_rows.py`
- `tools/TOOL_DESCRIPTIONS.md`
- `tests/tools/` (no companion tests exist for the three)

## Required Changes
- Identify the plan of `set_cycle_rows.py` and whether it is closed.
- Apply the three decisions; for a retirement follow `rules/pipeline.md` "Retiring a tool" (description row in the same change, whole-word search, sync check).
- For a kept tool, correct the description so it states the real scope.
- If the existence tool is kept, fix its output separator and add a test.

## Constraints
- Deletion needs the maintainer's confirmation of the file list.
- Do not wire any tool into a skill or a gate in this issue (that is the reason `D5` gave).

## Acceptance Criteria
- Each of the three has a recorded decision with a reason in the Plan and in `tools/TOOL_DESCRIPTIONS.md`.
- Retired tools: no live reference by whole-word search; sync and drift checks pass.
- Kept tools: description states the scope; output defect fixed if applicable.

## Testing Expectations
- Whole-word search, `check_tool_descriptions_sync.py`, `run_validation_gates.py` (fast); tests only if a tool is kept and changed.

## Documentation Impact
Yes: `tools/TOOL_DESCRIPTIONS.md`.

## Out of Scope
- The audit conversion tools (issue `auditret001`).
- The other ten kept aids; wiring any aid into skills or gates.

## Dependencies
- Related: `issues/20261220-122354_auditret001_audit-tools-retire.md` (same kind of decision, separate maintainer question).

## Unresolved Questions
- Which plan does `set_cycle_rows.py` belong to, and is it finished? (Unknown)
- Does the maintainer use the existence tool by hand? (Unknown; no usage record exists)

## AI Implementation Instruction
Re-run the comparison on two further procedures before deciding on the existence tool, and record whether the outputs differ in any case.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-122355
- **Related target files**: `tools/check_procedure_target_existence.py`, `tools/remove_list_lines.py`, `tools/set_cycle_rows.py`, `tools/TOOL_DESCRIPTIONS.md`
