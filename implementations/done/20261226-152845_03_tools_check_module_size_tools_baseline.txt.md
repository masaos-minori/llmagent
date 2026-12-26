## Goal
Record the new size of `tools/detect_stale_references.py` in the tools size baseline (`REQ-005`: stay within the size gate).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one row `detect_stale_references.py	<bytes>`.

## Assumptions
- The baseline row is a ceiling; a row at the file's exact size passes the gate (`tools/check_module_size.py` docstring).

## Design decisions
- Record the measured size, not a margin (Plan Risks).

## Alternatives considered
N/A: required by the size gate.

## Implementation
### Target file
`tools/check_module_size_tools_baseline.txt`

### Procedure
1. After the procedure of `tools/detect_stale_references.py` is done, measure `wc -c tools/detect_stale_references.py` and replace the number of the `detect_stale_references.py` row with it; keep the tab separator and the row order.

### Method
- Edit the one row by hand; do not run `--update-baseline`, which rewrites every row.

### Details
- Today's row: `detect_stale_references.py	43072`.

## Compatibility considerations
N/A: a gate baseline.

## Security considerations
N/A: a gate baseline.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no violation and no shrink notice for the row.

## Completion criteria
- The row equals the module's byte size and the gate passes.

## Out of Scope
- Other rows.

- The detector's other checks (symbols, imports, line citations, `# Before:` blocks), creating directories from any tool, and the binmod001 Plan and its procedures (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `detect_stale_references.py` row to the measured size | Completed | 20261226-154109 | 20261226-154109 |  |
| 2 | Run the tools size gate | Completed | 20261226-154109 | 20261226-154109 | full pytest Pass; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-005` (stay within the size gate)
- **Source issue**: issues/20261226-151338_stalenewdir001_new-package-target-dir.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-151927_stalenewdir001_new-package-target-dir.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-152845
- **Related target files**: `tools/check_module_size_tools_baseline.txt`
