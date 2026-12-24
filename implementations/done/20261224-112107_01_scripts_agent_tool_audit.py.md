## Goal
- Modify: add `append_event_async` (new); make `audit_approval` and `audit_stage_completed` async.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/tool_audit.py`, with its companion tests.

## Assumptions
- `append_event` waits on `.result()` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/tool_audit.py`
### Procedure
- Modify: add `append_event_async` (new); make `audit_approval` and `audit_stage_completed` async.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The turn_start, turn_end, tool_approval, stage_completed, and session-title fallback appends run on the append worker and the loop keeps running meanwhile.
- `REQ-002`: A cancellation during an append still lets the record be written and the turn-end view callback run, and a failure after cancellation is reported.

### Companion test files
- `tests/agent/test_tool_audit.py`
  - Procedure: Modify: await `audit_approval`.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The contract test shows each of the five events appended on the `audit-append` worker while another task progresses.
- A test cancels a waiting caller while an earlier append holds the worker: both records arrive, and a cancelled turn_end still runs the callback.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-112536 | 20261224-112536 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-112536 | 20261224-112536 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-112536 | 20261224-112536 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-104317_audit001_async-audit-append.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-111622_audit001_async-audit-append.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-112107
- **Related target files**: `scripts/agent/tool_audit.py`, `tests/agent/test_tool_audit.py`
