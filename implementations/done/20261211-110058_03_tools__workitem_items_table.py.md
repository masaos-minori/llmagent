## Goal
Add a reader that tells whether the Work Items Created table still holds only the placeholder row (`REQ-001`: the input of the `close-plan` gate).

## Scope
**Release unit**: close-plan-gate

## Assumptions
- The module imports `PLACEHOLDER_CELLS` and has `_table(lines)` returning `(header, [(line_index, cells)])`, raising `WorkItemsTableMissing` when the heading or table is absent (lines 51-69, checked in Step 3a).
- The module's docstring states it depends on `tools._workitem_markdown` only; the new function adds no import.

## Design decisions
- A public function `only_placeholder_rows` (new) takes the document text and returns True when the table exists, has at least one data row, and every data row's first cell, stripped of backticks and spaces, is in `PLACEHOLDER_CELLS`; False otherwise (including a missing heading, so a Plan without the section is not gated).
- Size 5223 bytes.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/_workitem_items_table.py`

### Procedure
1. After `add_rows`, add `only_placeholder_rows(text: str) -> bool` that splits the text into lines, calls `_table`, catches `WorkItemsTableMissing` and returns False, and applies the rule above.
2. Add the name to the module's `__all__` if it defines one.

### Method
- Reuse `cells[0].strip("`").strip() in PLACEHOLDER_CELLS`, the expression `add_rows` already uses.

### Details
- New symbol: `only_placeholder_rows` (new). A malformed table raises `WorkItemsError` as before; the caller decides (the gate treats it as not gated, see seq 04).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Covered by the seq 01 fixtures through `close-plan`; `uv run ruff check`, `uv run mypy tools/_workitem_items_table.py`, `uv run bandit tools/_workitem_items_table.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Completion criteria
- `only_placeholder_rows` (new) returns True for the template placeholder table, False for a table with a recorded row, and False when the heading is absent (`REQ-001`).

## Out of Scope
- Changing `add_rows`, `set_status`, or the table parser.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `only_placeholder_rows` (new) after `add_rows` | Completed | 20261211-113801 | 20261211-113801 | Files: tools/_workitem_items_table.py Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Run the stage tests that exercise it through close-plan | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 3 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261211-104218_toolwf001_close-plan-work-items.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105248_toolwf001_close-plan-work-items.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110058
- **Related target files**: `tools/_workitem_items_table.py`
