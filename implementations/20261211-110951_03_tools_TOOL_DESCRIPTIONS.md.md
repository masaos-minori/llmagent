## Goal
Update the `classify_changes.py` row for the new warning and exit condition (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The row at the table's `classify_changes.py` entry ends with `exit 1 on partly staged or unmerged paths.`
- Compatible overlap with the toolwf001, planfin001, and procspec001 procedures: they edit other rows; re-read the file before editing.

## Design decisions
- Replace the closing clause with `exit 1 on partly staged, unmerged, or split-rename paths` and add the phrase `flags a deleted path beside its added done/ twin` to the flagged states.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Edit the single row in place; keep it on one line.

### Method
- Keep the row's other options text unchanged.

### Details
- No symbols. Claims must match seq 02.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The row names the `split-rename` warning and the exit condition; the sync check passes (`REQ-004`).

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `classify_changes.py` row | Pending | — | — | Files: tools/TOOL_DESCRIPTIONS.md |
| 2 | Run the sync check and the validation gates | Pending | — | — |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261211-104222_gitrename001_detect-split-archival-renames.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105400_gitrename001_detect-split-archival-renames.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110951
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
