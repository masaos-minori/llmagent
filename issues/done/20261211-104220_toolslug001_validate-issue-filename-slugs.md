# Normalize and validate the filename slug of generated issues and work items

## Priority
Low

## Summary
`generate_workitem.py --kind issue` builds the slug by lowercasing the title and replacing spaces, so punctuation and long titles reach the filename, and no checker validates the slug. `skills/issue-creator/SKILL.md` requires `[a-z0-9_-]+` and at most four words. Normalize or refuse at generation and report a bad slug in the structure check.

## Background
- `slugify_title` is `title.strip().lower().replace(" ", "-")` (`tools/generate_workitem.py` lines 171-173); `plan` generation later refuses a slug outside `[a-z0-9_-]+` only when deriving a plan slug (lines 186-203) (Explicit in code).
- On 2026-12-11 the tool created an issue file whose slug contained `0.05` (a `.`) and, in another call, a six-word slug; both were renamed by hand to satisfy the skill rule (Operationally observed).
- `tools/check_workitem_structure.py` did not report either file name (Operationally observed; the structure check ran clean on the renamed and the original names).
- `skills/issue-creator/SKILL.md` Issue Filename Generation states the slug rule: lowercase, `[a-z0-9_-]+`, at most four words, articles and filler dropped (Explicit in docs).

## Problem
A generated issue can carry a filename that later makes `issue-to-plan` report `Blocked` (its Plan slug must match `[a-z0-9_-]+`), and the author learns it only then.

## Reason for Change
The failure appears two phases later and costs a rename plus a re-run; the rule is already written, only unenforced.

## Implementation Intent
Make `slugify_title` drop characters outside `[a-z0-9_-]` (mapping spaces and separators to `-`), cap the slug at four words, and refuse an empty result; add a `filename-slug` finding to `check_workitem_structure.py` for new files under `issues/`.

## Target Files or Areas
- `tools/generate_workitem.py`
- `tools/check_workitem_structure.py`
- `tests/tools/test_generate_workitem.py`
- `tests/tools/test_check_workitem_structure.py`

## Required Changes
- Normalize the slug at generation (drop disallowed characters, four-word cap, non-empty).
- Add the `filename-slug` finding for a file whose slug breaks the rule, limited to active `issues/` files so archived history is not reported.
- Add tests for a dotted title, a long title, and an empty result.

## Constraints
- `tools/generate_workitem.py` is 28059 bytes against the 32768-byte gate: the change must stay small and is measured before and after.
- Existing issue filenames, including archived ones with older slugs, are not renamed or reported.
- The timestamp and id parts of the filename are unchanged.

## Acceptance Criteria
- A title with punctuation produces a slug in `[a-z0-9_-]+` of at most four words.
- A file in `issues/` whose slug breaks the rule is reported with its path; files under `issues/done/` are not.
- The new tests fail before the change and pass after it.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
N/A: tool behavior is described in the `tools/TOOL_DESCRIPTIONS.md` row only if its text names slug handling.

## Out of Scope
- Renaming existing files.
- Changing the skill's slug rule.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether to truncate at four words or refuse a longer title (`不明`; truncation is the proposal, with the title kept in the H1).

## AI Implementation Instruction
Measure `wc -c tools/generate_workitem.py` before and after. Do not rename existing files. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104220
- **Related target files**: `tools/generate_workitem.py`, `tools/check_workitem_structure.py`, `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_workitem_structure.py`
