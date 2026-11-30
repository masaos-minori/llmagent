## Goal

Re-accept the recorded size ceiling for the ADR index at the post-edit size (REQ-005, the size gate must pass after the index row grows): the file is already at its recorded ceiling, so procedure 05's added citations exceed it.

## Scope
**Release unit**: decision record with its derived outputs

Plan row 7, Phase 3, changed in the same commit as procedure 05, whose citations produce the growth.

## Assumptions
- Only the `adr_01_index.md` key is touched. The `governance_03_issue-and-uncertainty-management.md` key (`:174`, ceiling 41548 B against the current 38712 B; `:168` at HEAD `6836c63a2`, moved by commit `01543a92a`) has headroom and shrinks with procedure 04, so it needs no change.
- The value is recorded as the accepted size, not as a ceiling with slack, so it must be written as the measured post-edit size.
- The comment above the entry is the file's convention for a re-acceptance; the existing comment at `:152-154` that names MCP-005 (recorded at `:147` at HEAD `6836c63a2`) is a dated historical record of an earlier re-acceptance and stays as written — this document adds its own dated comment, it does not rewrite that one.

## Design decisions
- Record the before and after sizes in the new comment, matching the existing comment form (`Re-accepted at N (date, plan/procedure): ... grew the index A -> B; the ceiling equals the accepted size.`).

## Alternatives considered
N/A: the gate has no other remedy — a `docs/` file at its recorded ceiling cannot grow without re-acceptance.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure
- Update the `adr_01_index.md` entry (`:151`, 50862 B at HEAD `53f63a84c`; recorded as `:145` at 50216 B at `6836c63a2`) to the measured post-edit size of `docs/10_adr/adr_01_index.md` and add the dated re-acceptance comment naming this Plan.

### Method
- Measure after procedure 05's edit is applied (`wc -c docs/10_adr/adr_01_index.md`), then write that number; do not copy the size recorded in the Plan, which is the pre-edit size.

### Details
- The file itself is 15820 B against the 24576 B `tools/` module gate, with no baseline entry, so the added comment stays inside the gate.

## Compatibility considerations
`check_docs_structure.py` reads this table through `SIZE_EXCEPTIONS`; no other consumer.

## Security considerations
N/A: data table.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` — recorded value equals the post-edit size.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` for the `tools/` gate.

## Completion criteria
The gate passes with the recorded value equal to the actual post-edit size, and the comment names the Plan, the date, and the before/after sizes.

## Out of Scope
No change to any other key in the table, no change to `check_docs_structure.py`, no change to the index row itself (procedure 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-accept the `adr_01_index.md` entry at the post-edit size with a dated comment | Pending | — | — | |
| 2 | Run `check_docs_structure.py` and the `tools/` module size gate | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (index row, generated manifest, and size ceiling agree)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `tools/_docs_size_exceptions.py`
