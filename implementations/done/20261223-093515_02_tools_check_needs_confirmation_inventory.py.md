## Goal
- Implement REQ-001 to REQ-003: warn on stale `Line Number` values of open entries.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/check_needs_confirmation_inventory.py`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.
- The line-citation Plan (gov003) is implemented first; until then the checker reports four line warnings (NC-013, NC-014, NC-015, NC-022).

## Design decisions
- Warnings only; a marker-less entry stays valid.
- Drift onto another non-blank line of the same section is not detected (accepted in the Plan).

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tools/check_needs_confirmation_inventory.py`
### Procedure
- Add the tests of the companion first and confirm they fail.
- Extend `NcEntry` with keyword defaults `section` and `line_number`, parse the `**Section:**` and `**Line Number:**` bullets, and reset them per entry.
- Add `check_line_numbers` (new), call it from `main()`, and describe it in the module docstring.
### Method
- Signature: `check_line_numbers` (new) takes the repository root and the entries and returns `list[Issue]` with severity `WARNING`, `file=INVENTORY_DOC_NAME`, the entry ID in the message. Keep `line_number` as the raw string so a non-integer can be reported.
### Details
- Only `status == "open"`. Source: a value containing `/` is repository-relative; otherwise search `docs/` recursively for the basename and require exactly one match.
- Warn when the source does not resolve, or the line is missing, not an integer, out of range, or blank.
- Section: remove one trailing parenthetical from the value, split on ` > `, and match the leading segments as nested headings; later segments that are no heading are ignored. Ignore headings inside fenced code blocks. The span starts at the heading line itself and ends before the next heading of the same or higher level.
- If the first segment is no heading, match a line starting with `**{segment}**`; the span ends before the next heading. Warn when neither is found or the line is outside the span.

### Companion test files
- `tests/tools/test_check_needs_confirmation_inventory.py`
  - Procedure: Add one test per branch with `tmp_path` fixtures: missing value, non-integer, out of range, blank line, unresolvable source, heading match, nested path, bold-label section, heading-like line in a fenced block, unknown section, line outside the section, non-open entry skipped, marker-less valid entry, warnings-only run returns 0.
  - Validation: The new tests fail before the implementation and pass after it.

## Compatibility considerations
N/A: no public interface change

## Security considerations
Read-only; a `Source File` value is read only from the repository inventory.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/tools/test_check_needs_confirmation_inventory.py -q` passes.
- `uv run python tools/check_needs_confirmation_inventory.py` exits 0 and, after gov003, reports no line warning.
- `uv run ruff check`, `uv run mypy` on both files.

## Completion criteria
- Each stale case yields one warning and the exit status stays 0.

## Out of Scope
- Fixing inventory values, other checkers, the exit-status contract, and `check_stale_resolved_markers`' flat lookup.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |
| 2 | Add or update tests per Validation plan | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261223-003420_gov006_nc-line-number-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072931_gov006_nc-line-number-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093515
- **Related target files**: `tools/check_needs_confirmation_inventory.py`, `tests/tools/test_check_needs_confirmation_inventory.py`
