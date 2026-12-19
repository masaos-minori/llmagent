# Audit unreferenced tools and add a retirement rule for one-off scripts

## Priority
Low

## Summary
`tools/` holds 133 public scripts, and 54 of them are named nowhere in `skills/`, `rules/`, `routing.md`, `AGENTS.md`, `CLAUDE.md`, `prompts/`, `docs/`, the pre-commit configuration, CI, `deploy/`, `scripts/`, or the build files. Several look like one-off batch scripts. Audit them, classify each as keep or retire, and add a rule for retiring a tool, because the repository rules cover adding a tool but not removing one.

## Background
- Measured on 2026-12-19 (`tools/[a-z]*.py`; names matched as whole words in the listed locations, excluding `tools/` itself and `tests/`): 133 public tools, 54 unreferenced. `tools/TOOL_DESCRIPTIONS.md` is 224,016 B (Operationally observed).
- Names that look batch-specific, with the date of the last commit that touched the file and the number of test files naming it (git history and grep): `close_memo3_docs` (2026-12-15, 0), `close_phase4_cycles` (2026-11-30, 1), `apply_phase4_cycle` (2026-11-30, 2), `remove_memo_lines` (2026-11-27, 1), `fix_rebase_notes_union` (2026-12-18, 0), `rename_audit_slot_tests` (2026-12-06, 0), `apply_audit_hand_decisions` (2026-12-06, 0), and `normalize_audit_capture_tests` (2026-12-06, 0) (Operationally observed).
- Overlapping families by name: `close_*` (four tools), `finalize_*` (two), `fix_procedure_*` (five), and step-status writers (`tools/manage_workitem_stage.py`, `tools/set_step_status_batch.py`, `tools/set_cycle_rows.py`) (Explicit by listing).
- `AGENTS.md` Global Rule 7 and `routing.md` "Adding a new tool" describe adding a tool and keeping `tools/TOOL_DESCRIPTIONS.md` in sync; neither describes retiring one (Explicit in docs).
- A tool without a reference may still be used through `find_tool.py`, so "unreferenced" does not mean "unused" (Needs confirmation per tool).
- Source: pipeline review of 2026-12-19 in the session chat. An earlier chat estimate of "about 60 of 181" counted underscore-prefixed helpers and is corrected here.

## Problem
Every retained script adds a row to `tools/TOOL_DESCRIPTIONS.md` and noise to `find_tool.py` results, and a one-off script with a generic name can be picked by mistake. Without a retirement rule, the inventory only grows, and no one can tell which scripts are still wanted.

## Reason for Change
No failure is shown, and usage is unproven, so this is Low. It is filed so the inventory question is tracked and decided, not left implicit.

## Implementation Intent
Produce an inventory first: for each unreferenced tool, record its last use (git history, tests, the document that created it) and classify it keep or retire. Add a short retirement rule next to the adding rule. Do not delete a tool in this issue; retirement of each approved tool is a follow-up that removes the script, its tests, and its description row together.

## Target Files or Areas
- `tools/TOOL_DESCRIPTIONS.md` (inventory input; rows change only in follow-ups)
- `routing.md` ("Adding a new tool" section, for the retirement rule)
- `AGENTS.md` (Global Rule 7, only if the owner wants the rule stated there)
- the candidate scripts under `tools/` (read-only in this issue)

## Required Changes
- Build the inventory table of the 54 candidates with last use, test references, and keep or retire.
- Group the overlapping families and state whether each could share one entry point.
- Propose a retirement rule: who approves it, what must be removed together (script, tests, description row, any gate or hook mapping), and the check that confirms nothing still calls it.
- Present the inventory and rule to the owner for approval.

## Constraints
- MUST NOT delete or modify any tool as part of this issue.
- A tool named by a pre-commit hook, CI job, or `rules/tool-gates.md` mapping is not a candidate.
- The retirement rule must keep `uv run python tools/check_tool_descriptions_sync.py` and `tools/run_validation_gates.py drift` passing.

## Acceptance Criteria
- The inventory lists every candidate with evidence and a keep or retire proposal.
- The retirement rule is written, approved by the owner, and placed in one canonical file with references from the other.
- No file under `tools/` changed in this issue.
- `uv run python tools/run_validation_gates.py` reports no failure for the changed documents.

## Testing Expectations
Not required: an audit and a rule, no behavior change.

## Documentation Impact
Yes. `routing.md` "Adding a new tool" gains the retirement counterpart, and `AGENTS.md` Global Rule 7 is touched only if the owner chooses to state the rule there.

## Out of Scope
- Deleting or merging any script.
- Changing `tools/find_tool.py` or the description format.
- Tools whose references exist.

## Dependencies
N/A: none. No open issue or Plan covers the tool inventory.

## Unresolved Questions
- Is each candidate still used ad hoc? (不明; no usage record exists beyond git history.)
- Does the owner want a retirement rule at all, or an annual audit instead? (不明.)

## AI Implementation Instruction
Do not run or modify any candidate tool; read its docstring and history only. Mark a tool `keep` whenever its usage cannot be ruled out. Report the inventory before proposing the rule.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180140
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`, `routing.md`, `AGENTS.md`
