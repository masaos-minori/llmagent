# State the stale detector's real import coverage where its docs say "start of a line"

## Priority
Low

## Summary
The stale-reference detector's docs say an import statement is checked when it starts a line. The check is narrower: a line-leading import is reported only when what follows is the end of the text or whitespace and a `#` (a trailing comment or a heading line). Make the wording match the behavior that a test already pins.

## Background
Observed on 2026-12-18 while planning the stale-marker guidance (the Plan for `issues/done/20261217-195114_wfimp003_new-marker-guidance.md`). A probe over seven placements of `from some.module import name` in a procedure document reported `import_missing` only for a statement at the end of the text, a statement followed by a trailing comment, and (by the existing test) a statement followed by a blank line and a heading. A statement followed by ordinary text, in a list item, or inside a code fence was not reported. The cause is the closing alternative `(?:\s*$|\s+#)` of `_IMPORT_RE` in `tools/detect_stale_references.py` (no `re.MULTILINE`). This is deliberate: `tests/tools/test_detect_stale_references.py` (`test_line_leading_import_followed_by_text_stays_unreported`) pins it with the reason that widening the coverage would abort procedures that add imports, and an earlier Plan recorded the decision. The wording in four places (the module docstring, the comment above `_IMPORT_RE`, the template, and the tool description) still says "at the start of a line" only.

## Problem
A procedure author who reads "only an import statement at the start of a line is checked" expects every line-leading import to be checked, and cannot predict when the detector reports one. The documented rule and the pinned behavior disagree.

## Reason for Change
The finding came out of the wfimp003 Plan, whose checklist and `import_missing` hint state the documented rule, so the wording should be corrected at its source. Nothing is time-sensitive: no check gives a wrong verdict.

## Implementation Intent
Describe the actual rule once, in the module docstring, and make the other places agree with it or point to it: a line-leading import statement is checked when it ends the text, is followed by a `#` comment, or precedes a heading; one followed by other text is not checked, by design. Do not change what the detector detects; the narrow coverage stays and stays pinned.

## Target Files or Areas
- `tools/detect_stale_references.py` (module docstring and the comment above `_IMPORT_RE`)
- `templates/implementation-procedure.md` (the "Marking what the procedure creates" bullet, or the checklist that replaces it)
- `tools/TOOL_DESCRIPTIONS.md` (the "Import references" bullet of the "Stale detector rules" section)

## Required Changes
- Replace the four statements that say only "at the start of a line" with the actual rule above.
- Keep the wording short and consistent across the three places.

## Constraints
Detection rules, `_IMPORT_RE`, exit codes, and `tests/tools/test_detect_stale_references.py` stay as they are. The module size ceiling of the detector (`tools/check_module_size_tools_baseline.txt`) must not be exceeded by the edit; if the docstring grows, shorten another sentence of it or coordinate with the sibling Plan that re-records that ceiling.

## Acceptance Criteria
- The module docstring, the template text, and the tool-description bullet state the same rule, and none of them says that every line-leading import is checked.
- `git diff` shows no change to `_IMPORT_RE` or to any test.
- `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skills_references.py`, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` pass.

## Testing Expectations
Not required: documentation and comment changes only. Run the three checks named in Acceptance Criteria and `uv run pytest tests/tools/test_detect_stale_references.py -q` to confirm that nothing else moved.

## Documentation Impact
The wording in the three target files is the whole change. No `docs/*.md` describes the detector.

## Out of Scope
Widening the import coverage (it would abort procedures that add imports); changing the hint or checklist text of the sibling Plan; any other detection rule.

## Dependencies
- Related: plans/20261218-101325_wfimp003_new-marker-guidance.md (also edits the template and the "Stale detector rules" section, and re-records the detector's size ceiling; do this issue after it, or merge the wording into that Plan's checklist before it is implemented).

## Unresolved Questions
- Whether the wording should be fixed inside the wfimp003 implementation instead of as a separate change: unknown; that Plan's UNK-01 records the observation and its Resolution Path assumes a separate Issue.

## AI Implementation Instruction
Keep the change to wording in the three listed places. Do not touch `_IMPORT_RE` or any test. Stop and report if the pinned test and the new wording cannot both be satisfied.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261218-102245
- **Related target files**: `tools/detect_stale_references.py`, `templates/implementation-procedure.md`, `tools/TOOL_DESCRIPTIONS.md`
