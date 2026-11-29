# Apply the leading-keyword rule to the Delete hint in fill_affected_areas.py

## Priority
Low

## Summary
`tools/fill_affected_areas.py` `change_kind` tests `delete` and `remove` as substrings anywhere in `Change Responsibility`, so an existing file whose row says "Modify: remove the JSONL assertions ..." is reported `Delete`.

## Background
Evidence (`Explicit in code`, checked 2026-11-29 while planning flowopt004): over the 61 target rows of the Plans in `plans/`, `change_kind` returns `Delete` for 4 rows whose text starts with `Modify`; one of them (`tests/eventbus/test_eventbus_publish.py`, "Modify: remove the JSONL-content assertions ...") is currently masked as `Create` by the substring `new` and becomes `Delete` once flowopt004 stops treating `new` as a create hint.

## Problem
The Delete hint has the same substring flaw as the Create hint; the convention is that the leading word of the cell states the kind (`Modify` leads 3348 of the 8216 rows of all Plans).

## Reason for Change
A wrong `Change` value in the `Affected areas` table and a wrong churn, bus factor, and `deploy.sh` mapping for an existing file.

## Implementation Intent
Treat `delete` or `remove` as a Delete signal only at the start of the cell (same leading-keyword rule as the Create hint), keeping `create and remove` as `Create`.

## Target Files or Areas
- `tools/fill_affected_areas.py`
- `tests/tools/test_fill_affected_areas.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Apply the leading-keyword rule to `DELETE_HINTS`.
- Re-run `fill_affected_areas.py` over the Plans in `plans/` before and after and list each changed row.
- Add tests: "Modify: remove the assertions" is `Modify`; "Remove the shim" and "Delete the module" are `Delete`.

## Constraints
- Depends on the flowopt004 change landing first, so the Create rule is not edited twice.

## Acceptance Criteria
- [ ] "Modify: remove ..." is `Modify`; a cell that starts with `Delete` or `Remove` is `Delete`.
- [ ] The before and after comparison is listed and each difference justified.

## Testing Expectations
`uv run pytest tests/tools/test_fill_affected_areas.py`; ruff, mypy, bandit.

## Documentation Impact
Yes. The `fill_affected_areas.py` row of `tools/TOOL_DESCRIPTIONS.md`.

## Out of Scope
- The Create hint (flowopt004).

## Dependencies
Depends on the flowopt004 Plan landing first.

## Unresolved Questions
- Decided 2026-11-29 (issue-to-plan): `Modify` unless the cell names a file (adding is a modification).
- Verified 2026-11-29: a leading-keyword rule alone is not enough (of 332 rows that start with `delete` or `remove`, 235 name files that still exist); the Plan uses a leading keyword plus a file noun within five words, or the `Delete` label (flagged rows over all Plans: 619 to 53; the 7 `Delete` rows of the active Plans are all wrong today and become `Modify`).

## AI Implementation Instruction
Change matching only; stop and report if the comparison shows a row that was right before and is wrong after.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: raised while verifying flowopt004
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261129-101701
- **Related target files**: `tools/fill_affected_areas.py`, `tests/tools/test_fill_affected_areas.py`, `tools/TOOL_DESCRIPTIONS.md`
