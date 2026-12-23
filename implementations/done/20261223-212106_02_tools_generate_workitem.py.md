## Goal
- Record only a free timestamp in a new marker.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/generate_workitem.py`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/generate_workitem.py`
### Procedure
- In `find_or_record_pass_timestamp`, after the marker search, replace the candidate by the helper result, passing `PLANS_DIR` and `IMPLEMENTATIONS_DIR`.
- Keep the file under the 32768 B module limit.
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
- `uv run python tools/check_module_size.py`

## Completion criteria
- An existing marker is returned unchanged; a new marker is free.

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-193209_proctime001_procedure-timestamp-collision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-194544_proctime001_procedure-timestamp-collision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-212106
- **Related target files**: `tools/generate_workitem.py`
