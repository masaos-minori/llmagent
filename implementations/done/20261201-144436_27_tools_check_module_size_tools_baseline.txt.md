## Goal
Record the new size of each baselined tool that grew in this change, and nothing else (`REQ-007`: `check_module_size.py` passes with no stale entry).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the lines of the four baselined tools this Plan touches: `check_compat_shims.py`, `check_docs_consistency.py`, `check_docs_content_policy.py`, and `check_docs_quality.py`.
- Runs after Phase 3, when every size is final. If no tool grew, the file stays unchanged and the procedure ends `N/A: no baselined tool grew`.

## Assumptions
- Replacing an import by one on a new line can add a few bytes; a size above the record fails the gate (a regression), and a file back under 24576 B makes its entry stale. All four stay far above the gate (32 to 40 KB), so no entry becomes stale (Plan row 27 evidence).
- Today's records: 35828, 40577, 32102, and 34685 B.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Raise a record by exactly the measured growth and only for a tool this Plan edited; never lower or touch another entry here.

## Alternatives considered
- Run `--update-baseline`: rejected, it could rewrite entries this Plan did not change.

## Implementation
### Target file
`tools/check_module_size_tools_baseline.txt`

### Procedure
1. Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
2. For each reported regression of a tool named in Scope, replace its recorded size by `wc -c` of the file.
3. Run the check again.

### Method
- Keep the tab-separated `name<TAB>size` format and the existing order.

### Details
- A growth larger than the import lines can explain is a finding to report, not a record to raise (Plan UNK-02).

## Compatibility considerations
N/A: a data file read only by `tools/check_module_size.py`.

## Security considerations
N/A: data file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` passes with no regression and no stale entry.

## Completion criteria
- The check passes; every changed record equals the measured size of a tool this Plan edited.

## Out of Scope
- Any other baseline entry and any other baseline file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-150534 | 4 improved entries tightened to current wc -c |
| 2 | Run the checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | — | 20261201-165225 | tests and 18-tool characterization equal to HEAD |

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
- **Requirement ID**: `REQ-007` (module size gate passes)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tools/check_module_size_tools_baseline.txt`
