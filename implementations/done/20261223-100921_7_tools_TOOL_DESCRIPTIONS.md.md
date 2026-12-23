## Goal
The catalog rows describe `--file` and the `clean_path` behavior (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/TOOL_DESCRIPTIONS.md`.
- Out of scope: Rows of other tools (wf002, wf004 Plans).

## Assumptions
- Rows exist for `_workitem_fields.py` (shared base) and `check_workitem_traceability.py` (work item and input tables).
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf002 and wf004 Plans; compatible (different rows), and the three are implemented one after another.

## Design decisions
- Edit only the sentences about these two tools.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Add one clause to each of the `check_workitem_traceability.py` rows (`--file PATH...` restricts the report to named documents) and to the `_workitem_fields.py` row (`clean_path` unwraps the first backtick pair).

### Method
`Edit` of table rows; keep each row on one line.

### Details
Locate with `rg -n "check_workitem_traceability.py|_workitem_fields.py" tools/TOOL_DESCRIPTIONS.md`.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: the catalog rows describe `--file` and `clean_path`.

## Out of Scope
- Rows of other tools (wf002, wf004 Plans).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-092803_wf001_traceability-citation-exact-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100107_wf001_traceability-citation-exact-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-100921
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
