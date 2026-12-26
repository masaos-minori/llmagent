## Goal
- Report an archived Plan with unfinished rows once all listed procedures are archived.

## Scope
**Release unit**: N/A: not part of a release unit
- In: `tools/_workitem_archived_check.py`. Out: every other file.

## Assumptions
- Requirements: REQ-001.

- Plan claims were checked against the repository on 2026-12-26; corrections are recorded in the Plan.
- Overlapping Frozen Plans change different sections of the shared files (compatible); the Plan order is the fix order.

## Design decisions
- Listed procedures are `Work Items Created` rows of Type `Procedure`; all must exist in `implementations/done/`. Unfinished rows are Execution Status or work item rows. With `only`, judge a Plan named itself or through a listed procedure. Skip the scan when `done_dir` is passed. The finding names the `set-step-status` remedy.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tools/_workitem_archived_check.py`
### Procedure
- Add a Plan scan called from `find_archived_status_findings`.
### Method
- Edit in place, following the surrounding style.
### Details
- Listed procedures are `Work Items Created` rows of Type `Procedure`; all must exist in `implementations/done/`. Unfinished rows are Execution Status or work item rows. With `only`, judge a Plan named itself or through a listed procedure. Skip the scan when `done_dir` is passed. The finding names the `set-step-status` remedy.

## Compatibility considerations
N/A: existing Plans and callers stay valid.

## Security considerations
N/A: repository tooling and instructions only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_workitem_structure.py -q`

## Completion criteria
- Report an archived Plan with unfinished rows once all listed procedures are archived.

## Out of Scope
- Behavior not named by REQ-001.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |
| 2 | Add or update tests per Validation plan | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261226-074452_planclose001_close-status-and-deploy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075402_planclose001_close-status-and-deploy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-123710
- **Related target files**: `tools/_workitem_archived_check.py`
