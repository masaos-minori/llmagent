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
| 1 | Update the `classify_changes.py` row | Completed | 20261211-141005 | 20261211-141005 | Files: tools/TOOL_DESCRIPTIONS.md. Assumption mismatch: the file holds an index row and a description row per tool, so both classify_changes.py rows (index 152, description 392) were updated instead of the single row the Assumptions state; freshness reported changed: tools/TOOL_DESCRIPTIONS.md, so the rows were re-read against seq 02 before editing |
| 2 | Run the sync check and the validation gates | Completed | 20261211-141005 | 20261211-141005 | check_tool_descriptions_sync.py: No issues found; run_validation_gates.py: all 10 reported gates Pass; plan-batch: row maps to the validation-sequence row and stayed In Progress until the end-of-batch full suite: 19251 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
