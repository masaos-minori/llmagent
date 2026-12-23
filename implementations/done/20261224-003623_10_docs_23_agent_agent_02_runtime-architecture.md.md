## Goal
- Modify: name run_approval_checks (through _decide_approval) as the approval-side enforcement point.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/23_agent/agent_02_runtime-architecture.md`.

## Assumptions
- Enforcement Points list (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/23_agent/agent_02_runtime-architecture.md`
### Procedure
- Modify: name run_approval_checks (through _decide_approval) as the approval-side enforcement point.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: check_approval and append_event_async are removed and no test or document refers to them.
- `REQ-003`: The documents name the live functions and the manifest and reference match.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- rg -n -e '\bcheck_approval\b' -e 'append_event_async' scripts tests docs registry finds nothing.
- uv run python tools/generate_reference_table.py --check passes.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-013258 | 20261224-013258 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-013258 | 20261224-013258 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/done/20261223-234829_mcpcall006_remove-test-only-wrappers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001650_mcpcall006_remove-test-only-wrappers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003623
- **Related target files**: `docs/23_agent/agent_02_runtime-architecture.md`
