# Implementation Procedure: `tools/check_docstrings_baseline.txt`

## Goal

Remove the two `missing separator` baseline rows for the two formatter modules from `tools/check_docstrings_baseline.txt`, in the same edits that delete the modules (procedures 02-03), so `check_docstrings.py` compares the post-merge inventory with the post-merge baseline (Plan REQ-008).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- Two baseline-line deletions; every other row byte-identical (Plan AC-4: `git diff` shows exactly two removed lines, no additions).

## Assumptions

- Execution order: procedures 02-03 delete the two module files; this document's two line-deletions land in the same commit as those deletions (Plan Constraints bullet 4 — the check compares the live inventory with the baseline, so file-deletion and row-removal must be atomic).
- Rows located by token, not line number (baseline is shared with `crawlrev011`, `flowrev020`, `mcpsrvrev005`-`008` row edits — Plan Assumptions bullet 2): `mcp_servers/file/delete_formatter.py<TAB>missing separator` at HEAD `fb1815a31` line `:122` and `mcp_servers/file/write_formatter.py<TAB>missing separator` at `:131` (Issue cites `:126`/`:135`, which are `delete_tools.py` and `write_service.py` rows that must survive — Plan Verification corrections).
- File is 242 lines at HEAD; the new `formatters.py` docstring is separator-compliant (procedure 01 Assumptions), so it adds no row and `check_docstrings.py` reports no new finding for it.

## Design decisions

- Token-located single-line deletions rather than regenerating the baseline file: regeneration would rewrite rows other plans and gates depend on byte-for-byte (Plan Verification constraints on the baseline file).

## Alternatives considered

- N/A: leaving the rows would make `check_docstrings.py` fail with baseline entries pointing at nonexistent files (Plan Constraints bullet 4).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure

1. Delete the exact line `mcp_servers/file/delete_formatter.py<TAB>missing separator` (HEAD `:122`).
2. Delete the exact line `mcp_servers/file/write_formatter.py<TAB>missing separator` (HEAD `:131`).
3. No other edit: no reordering, no regeneration, no trailing-newline change (242 lines -> 240 lines).

### Method

- Token witnesses (unique matches before deletion): `rg -n "^mcp_servers/file/delete_formatter\.py\b" tools/check_docstrings_baseline.txt` -> exactly 1 line; `rg -n "^mcp_servers/file/write_formatter\.py\b" tools/check_docstrings_baseline.txt` -> exactly 1 line. After deletion both report no match.
- Do not touch: the neighboring `delete_tools.py` (`:125` before edits) and `write_service.py` (`:134` before edits) rows, and every other row.

### Details

- Baseline line format: `path<TAB>issue` (TAB-separated, one issue per line; the check's finding for these files is `missing separator` — `tools/check_docstrings.py:105`).

## Compatibility considerations

- `tools/check_docstrings_baseline.txt` is not rsynced to production (Plan row 9 transport): no deploy-side edit needed.

## Security considerations

- N/A: data-file line deletions only.

## Rollback considerations

- N/A: revert the single 016 commit; the rows return with the modules.

## Validation plan

- `uv run python tools/check_docstrings.py` -> clean, with no finding naming `delete_formatter.py`, `write_formatter.py`, or `formatters.py` (AC-4).
- `git diff -- tools/check_docstrings_baseline.txt` -> exactly two removed lines, zero added lines (AC-4).
- End-of-unit: full-suite/gates run (this document is the last unit member).

## Completion criteria

- The baseline file is 240 lines, contains no `delete_formatter` or `write_formatter` token, and `check_docstrings.py` is clean against the merged tree.

## Out of Scope

- The module deletions (02-03) that this edit is atomic with, and every other baseline row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the two token-located rows per Procedure/Method/Details | Completed | 20261218-090211 | 20261218-094315 | REQ-008; same commit as 02-03 Files: tools/check_docstrings_baseline.txt (2 rows removed, 242->240) |
| 2 | Run `check_docstrings.py` + `git diff` two-removed-lines witness | Completed | 20261218-094315 | 20261218-094315 | AC-4 git diff: exactly 2 removed lines, 0 added; tokens absent |
| 3 | Static gates covered by the end-of-unit run after this member | Completed | 20261218-100421 | 20261218-100421 | Batch mode: single full-suite/gates run at end of the release unit Batch mode (release unit): full-suite/gates at end of unit; end-of-unit: full suite 19919 passed/1 skipped; coverage diff-cover 100% (fail-under=90); file dir 493 collected; tests/mcp_servers 4802 collected |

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
- **Requirement ID**: REQ-008 (baseline and gate clean after the merge)
- **Source issue**: `issues/20261214-174016_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-093511_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-090211
- **Related target files**: `tools/check_docstrings_baseline.txt`
