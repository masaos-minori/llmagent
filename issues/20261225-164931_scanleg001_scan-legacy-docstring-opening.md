# scan_legacy_test_references counts a docstring opening line as executable

## Priority
Low

## Summary
`tools/scan_legacy_test_references.py` classifies a docstring line that shares its line with the opening quotes as an executable reference instead of prose, inflating the executable count the consumer scan reports.

## Background
The tool is a read-only aid for the `issue-to-plan` Step 3 consumer scan; its docstring promises that docstring prose is counted separately so a prose-only hit is not mistaken for a dependency. Found while writing its first companion (`plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`), whose fixtures use a quote-only opening line and so do not pin the defect.

## Problem
`classify` (`tools/scan_legacy_test_references.py:62-70`) takes `text.split('"""', 2)[1]` as the docstring body and compares each source line with the body's lines. The first body line is the text after the opening quotes, so it never equals the raw source line that starts with the quotes and is counted as executable. Measured with a fixture whose docstring starts as `"""Module about widget_probe.`: executable hits were 2, expected 1.

The scan decides whether a retired name still has a real dependency; a spurious executable hit makes a prose-only file look like a consumer.

## Reason for Change
Prose detection should not depend on exact line equality with the extracted body.

## Implementation Intent
Compare against the source lines inside the docstring span (by line index of the two triple quotes), or strip the quotes from the raw line before the membership test.

## Target Files or Areas
- `tools/scan_legacy_test_references.py` (`classify`)
- `tests/tools/test_scan_legacy_test_references.py`

## Required Changes
- Classify the docstring opening line as prose.
- Add a pin with a same-line opening quote.

## Constraints
- Keep the output format and exit codes unchanged.
- Keep the module free of retired-name literals (the tool takes names as arguments).

## Acceptance Criteria
- The fixture above reports executable=1.
- Existing pins pass unchanged.

## Testing Expectations
`uv run pytest tests/tools/test_scan_legacy_test_references.py`; a mutation back to line equality fails the new pin.

## Documentation Impact
None.

## Out of Scope
Other docstring forms (single quotes, nested docstrings).

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change `classify` only; keep the diff small. Run the validation gates before committing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; found during `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164931
- **Related target files**: `tools/scan_legacy_test_references.py`, `tests/tools/test_scan_legacy_test_references.py`
