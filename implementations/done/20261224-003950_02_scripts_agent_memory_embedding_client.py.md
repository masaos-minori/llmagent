## Goal
- Modify: remove the three status fields and the `resets_in_sec` computation in `get_status`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/memory/embedding_client.py`, with its companion tests.

## Assumptions
- services.py get_activation_mode and get_counters (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/memory/embedding_client.py`
### Procedure
- Modify: remove the three status fields and the `resets_in_sec` computation in `get_status`.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `EmbeddingClientStatus` holds only `enabled` and `circuit_open`, and the local-only URL rejection is unchanged.

### Companion test files
- `tests/agent/memory/test_embedding_client.py`
  - Procedure: Modify: replace status `local_only` assertions with `_config.local_only` and delete the status-reflection test.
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
- Status has two fields, and a non-local URL with `local_only=True` still raises `ValueError`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015124 | 20261224-015124 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015124 | 20261224-015124 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015124 | 20261224-015124 |  |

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
- **Source issue**: issues/done/20261223-235111_memory006_remove-unused-memory-options.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002357_memory006_remove-unused-memory-options.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003950
- **Related target files**: `scripts/agent/memory/embedding_client.py`, `tests/agent/memory/test_embedding_client.py`
