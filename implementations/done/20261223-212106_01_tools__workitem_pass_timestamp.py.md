## Goal
- Create the helper that picks a pass timestamp no other Plan holds.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/_workitem_pass_timestamp.py`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/_workitem_pass_timestamp.py` (new)
### Procedure
- Create a leaf module with `next_free_timestamp` (new) taking the candidate, the Plan path, the plans directory and the implementations directory.
- Collect the marker values of other Plans (`*.md` and `done/*.md` of the plans directory) and the filename prefixes of documents whose `Source plan` names another Plan.
- While the candidate is taken, add one second.
### Method
- Direct edit of the file.
### Details
- N/A: the Procedure bullets are complete.

## Compatibility considerations
N/A: no public contract or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_workitem.py -q`

## Completion criteria
- The returned value is a valid `YYYYMMDD-HHMMSS` string that no other Plan holds.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-212326 | 20261223-212326 | Implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261223-212326 | 20261223-212326 | Implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-212326 | 20261223-212326 | Implemented and validated |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-193209_proctime001_procedure-timestamp-collision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-194544_proctime001_procedure-timestamp-collision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-212106
- **Related target files**: `tools/_workitem_pass_timestamp.py`
