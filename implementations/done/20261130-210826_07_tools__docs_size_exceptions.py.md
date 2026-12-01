## Goal

Re-accept the recorded size ceiling for the ADR index at the post-edit size (REQ-005, the size gate must pass after the index row grows): the file is already at its recorded ceiling, so procedure 05's added citations exceed it.

## Scope
**Release unit**: decision record with its derived outputs

Plan row 7, Phase 3, changed in the same commit as procedure 05, whose citations produce the growth.

## Assumptions
- Only the `adr_01_index.md` key (`:151`) is touched. The `governance_03_issue-and-uncertainty-management.md` key is at
  `:178` (corrected 2026-12-01 at HEAD `3f637170d` from `:174`; `:168` at HEAD `6836c63a2`, moved by commit `01543a92a`)
  and its recorded value 42172 equals the current file size. Procedure 04 removes an entry, so the file drops below the
  recorded value; since the table value is read as a ceiling (`tools/check_docs_structure.py:81`), a shrink needs no
  re-acceptance and this key needs no change. The `:152-154` comment block that names MCP-005 stays as written, and the
  `SHARED-003` comment at `:175-177` that records the 38712 -> 42172 growth is historical.
- The value is recorded as the accepted size, not as a ceiling with slack, so it must be written as the measured post-edit size.
- The comment above the entry is the file's convention for a re-acceptance; the existing comment at `:152-154` that names MCP-005 (recorded at `:147` at HEAD `6836c63a2`) is a dated historical record of an earlier re-acceptance and stays as written — this document adds its own dated comment, it does not rewrite that one.

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: the `adr_01_index.md` entry is at `:151` with value 50862, equal to the current file size, and the
  comment that records the previous re-acceptance spans `:148-150`; the comment that names MCP-005 spans `:152-154`
  (`MCP-005` at `:153`) and is not this procedure's to rewrite.
- Two corrections, recorded above: the `governance_03` key is at `:178` and both its recorded value and the current file
  size are 42172 B, and this module is 16726 B / 217 lines, not 15820 B. The conclusion is unchanged because
  `check_docs_structure.py:81` reads the table value as a ceiling, so a shrink cannot fail the gate while a growth
  against an equal-value entry can.
- Seven entries in the exceptions table currently equal their file's measured size, which is the file's convention for an
  accepted size; the index entry is one of them, so this procedure must write the measured post-edit size, not a value
  with slack.
- Executed 2026-12-01. The `adr_01_index.md` entry was re-accepted at the measured post-edit size 51420 B and the entry
  is now at `:155` (the added dated comment at `:151-154` pushed it down by 4 lines); the comment names the Plan
  (`adrr018`), the date, and the growth 50862 -> 51420. The `governance_03` key was not touched: procedure 04's deletion
  dropped that file to 40089 B, below the recorded ceiling 42172, which needs no re-acceptance. The comment that names
  MCP-005 (`:153` before this edit) is unchanged. The module is now 17047 B / 221 lines against the 24576 B gate.
  `check_docs_structure.py` passes on the index and on `docs/**/*.md`; ruff format and check are clean; the `tools/`
  module size gate passes; `mypy --no-namespace-packages tools` reports no issues.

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
- The file itself is 16726 B / 217 lines (measured 2026-12-01 at HEAD `3f637170d`; the 15820 B figure is stale) against
  the 24576 B `tools/` module gate, with no baseline entry, so the added comment stays inside the gate.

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
| 1 | Re-accept the `adr_01_index.md` entry at the post-edit size with a dated comment | Completed | — | — | entry re-accepted at measured 51420 with the dated comment naming adrr018 and the growth 50862 -> 51420; now at :155 |
| 2 | Run `check_docs_structure.py` and the `tools/` module size gate | Completed | — | — | check_docs_structure passes on the index and docs/**/*.md; tools/ module size gate, ruff, and mypy clean |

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
