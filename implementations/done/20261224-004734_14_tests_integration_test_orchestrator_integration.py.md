## Goal
- Modify: update the imports of the merged modules.

## Scope
**Release unit**: change
- One target file: `tests/integration/test_orchestrator_integration.py`.

## Assumptions
- `rg 'llm_types|llm_payload|llm_transport_errors' tests` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/integration/test_orchestrator_integration.py`
### Procedure
- Modify: update the imports of the merged modules.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The three modules are deleted and their contents live in `types.py`, `llm_reconnect.py`, and `llm_sse_stream.py`.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'llm_types|llm_payload\b|llm_transport_errors' scripts` returns nothing, `lint-imports` passes, and each target is under 32768 bytes.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-024307 | 20261224-024307 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261224-000309_shared005_merge-llm-helper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003159_shared005_merge-llm-helper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004734
- **Related target files**: `tests/integration/test_orchestrator_integration.py`
