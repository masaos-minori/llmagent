## Goal
The `check_evidence_freshness.py` rows describe the qualifier (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/TOOL_DESCRIPTIONS.md`.
- Out of scope: Rows of other tools.

## Assumptions
- Two rows describe `check_evidence_freshness.py` (work item table and input table).
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf001 and wf004 Plans; compatible (different rows).

## Design decisions
- Edit only these two rows.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
State that a changed file cited only with line numbers is marked `[cited lines touched]` or `[cited lines untouched]` (informational; exit code unchanged).

### Method
`Edit` of table rows.

### Details
Locate with `rg -n "check_evidence_freshness.py" tools/TOOL_DESCRIPTIONS.md`.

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
- `AC-3`: the rows describe the qualifier.

## Out of Scope
- Rows of other tools.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-102244 | 20261223-102244 | Implemented; gates pass |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | 20261223-102244 | 20261223-102244 | Implemented; gates pass |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-092902_wf002_procedure-sentence-anchors.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100336_wf002_procedure-sentence-anchors.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-101933
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
