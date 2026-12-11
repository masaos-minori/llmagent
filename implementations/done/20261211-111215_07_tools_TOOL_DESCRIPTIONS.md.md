## Goal
Update the rows of the three tools for the write modes (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Each tool has one row; edit those three rows only.
- Compatible overlap with the toolwf001, gitrename001, and procspec001 procedures: they edit other rows; re-read the file before editing.

## Design decisions
- One added clause per row.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. `check_evidence_freshness.py`: state `record --write` patches the Evidence revision line of the document and refuses on a missing line or uncommitted cited files.
2. `generate_requirement_traceability.py`: state that `--insert` also generates the table skeleton and `--columns FILE` fills empty author columns from a JSON map.
3. `fill_affected_areas.py`: state the `--blast FILE=LEVEL[: reason]` option.

### Method
- Edit in place; keep each row on one line.

### Details
- No symbols; claims must match seq 02, 04, and 06.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The three rows describe the write modes and the sync check passes (`REQ-004`).

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the three rows | Completed | 20261211-131754 | 20261211-131754 | Files: tools/TOOL_DESCRIPTIONS.md Files: tools/TOOL_DESCRIPTIONS.md. Assumption mismatch: the file holds an index row and a description row per tool, so six rows were updated (index 134, 136, 169; description 370, 372, 390) instead of three, because the stale claims (Read-only, It writes nothing, Blast Radius is always the placeholder, --insert fills a placeholder-only table) appear in both tables. Freshness skip did not apply (changed: tools/TOOL_DESCRIPTIONS.md), so the three tools' rows were re-read against seq 02, 04, 06 before editing |
| 2 | Run the sync check and the validation gates | Completed | 20261211-131754 | 20261211-131754 | check_tool_descriptions_sync.py: No issues found; run_validation_gates.py: all reported gates Pass |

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
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105528_planfin001_plan-finalize-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111215
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
