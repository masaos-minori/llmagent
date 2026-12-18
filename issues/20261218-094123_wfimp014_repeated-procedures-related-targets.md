# Resolve the single-path Related target files in generate_repeated_procedures

## Priority
Low

## Summary
Decide and fix how `tools/generate_repeated_procedures.py` handles a body template that carries a `### Companion test files` section, because it writes only the row path to `Related target files`, the same defect that was fixed in `tools/generate_procedures_from_spec.py`.

## Background
- Explicit in code: `render_document` in `tools/generate_repeated_procedures.py` appends a Traceability block whose `Related target files` value is `` `{row.path}` `` only (line 151). The tool has no companion handling: a search for `companion` and `tests/` in the file finds nothing.
- Explicit in code: the tool refuses a template only for a `## Traceability` heading, an unknown placeholder, a path that is not a Plan row or is listed twice, differing `Change Responsibility` texts, and an existing output path. A template that contains a `### Companion test files` section is not refused.
- Explicit in code: `tools/check_workitem_traceability.py` (`find_target_file_mismatches`) requires the target first and every companion for a document that has that section, so a document made from such a template would be rejected at commit time by the `workitem-traceability` hook.
- Documented fix for the sibling tool: `plans/done/20261218-093203_wfimp001_companion-related-targets.md` (its Unknowns entry UNK-01 recorded this tool as not covered).

## Problem
The tool can write a procedure that the repository's own checker rejects, if a template ever includes companions. Whether that path is used in practice is not known.

## Reason for Change
The same defect class caused 16 manual fixes in the batch that motivated the sibling fix. Settling it here prevents a repeat, but nothing shows the path is used today, so there is no urgency.

## Implementation Intent
First confirm whether the tool can be reached with a companion section (a dry run with such a template). Then choose between the two fixes and apply the cheaper one: write the companions after the target in `Related target files`, as the sibling tool does, or refuse a template that contains a companion section, with a message that points to `generate_procedures_from_spec.py`. Do not change the checker.

## Target Files or Areas
- `tools/generate_repeated_procedures.py`
- `tests/tools/test_generate_repeated_procedures.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Reproduce the behavior with a throwaway Plan and a template that has a companion section; record the result in the issue's follow-up Plan.
- Implement the chosen fix, and add a test for a template with a companion section and one without (the latter byte-identical to the current output).
- Update the tool's rows in `tools/TOOL_DESCRIPTIONS.md` if the described behavior changes.

## Constraints
- The output for a template without a companion section MUST stay byte-identical.
- The checker and `templates/implementation-procedure.md` are not changed.

## Acceptance Criteria
- A template with a companion section either yields a document that passes `uv run python tools/check_workitem_traceability.py --active-only`, or is refused with a non-zero exit and nothing written.
- A template without a companion section produces exactly the current output.
- The new tests fail on the previous behavior.

## Testing Expectations
Unit tests in `tests/tools/test_generate_repeated_procedures.py`; `uv run python tools/check_workitem_traceability.py --active-only`; `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows of this tool only, if the described grammar or output changes.

## Out of Scope
- `tools/generate_procedures_from_spec.py` (already handled) and the other generators.
- Fixing documents that were already generated.

## Dependencies
N/A: none

## Unresolved Questions
- Needs confirmation (Confidence Low): whether any real template for this tool contains a companion section. The tool selects rows with an identical `Change Responsibility`, which suggests code rows without companions, but the code does not forbid them.
- Needs confirmation: which of the two fixes the owner prefers (write the companions, or refuse the template).

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Reproduce first; if the path is unreachable in practice, report that and let the owner decide whether to close the issue. Do not change what any checker detects.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261218-093203_wfimp001_companion-related-targets.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261218-094123
- **Related target files**: `tools/generate_repeated_procedures.py`, `tests/tools/test_generate_repeated_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`
