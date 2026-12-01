## Goal
Remove the `manage_workitem_stage.py` entry from the tools module-size baseline, because the file drops under the gate once the read commands are gone (`REQ-005`: `check_module_size.py` passes with no stale entry).

## Scope
**Release unit**: stage-read-removal

- In scope: the single line `manage_workitem_stage.py` with its recorded size in `tools/check_module_size_tools_baseline.txt`.
- Runs after seq 04 (the code removal), because the entry is stale only after the file is under the gate.

## Assumptions
- `tools/check_module_size.py` reports a baseline entry for a file back under the limit as stale and fails (`STALE BASELINE ENTRIES`), so the entry must go (checked in Step 3a against the tool's logic).
- Measured evidence: the file is 26018 B before the removal and about 22174 B without the three functions, against the 24576 B gate. If after seq 04 the file is still over the gate, do not remove the entry: lower its recorded size to the new size instead (Plan UNK-02, a Fallout amendment of this row).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Edit the file by hand rather than running `--update-baseline`, which could rewrite other entries.

## Alternatives considered
N/A: a one-line data edit specified by the Plan.

## Implementation
### Target file
`tools/check_module_size_tools_baseline.txt`

### Procedure
1. Measure `wc -c tools/manage_workitem_stage.py` after seq 04.
2. If it is below 24576, delete the line `manage_workitem_stage.py` and its size; otherwise replace the size by the measured value and report it.

### Method
- Keep the file's tab-separated `name<TAB>size` format and its sort order for the other lines.

### Details
- Run the check command below; a clean pass shows the baselined module count one lower.

## Compatibility considerations
N/A: a data file read only by `tools/check_module_size.py`.

## Security considerations
N/A: data file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` passes with no stale entry.

## Completion criteria
- The baseline holds no entry for a file under the gate, and the check passes.

## Out of Scope
- Any other baseline entry and any other baseline file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-112643 | 20261201-112643 | Files: tools/check_module_size_tools_baseline.txt Entry manage_workitem_stage.py removed; the file is 21198 B, under the 24576 B gate |
| 2 | Run the module-size gate named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261201-112643 | 20261201-112643 | check_module_size.py: STALE BASELINE ENTRIES before the edit, OK after |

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
- **Requirement ID**: `REQ-005` (no stale baseline entry)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tools/check_module_size_tools_baseline.txt`
