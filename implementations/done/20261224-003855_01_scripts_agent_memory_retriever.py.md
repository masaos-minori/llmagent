## Goal
- Modify: remove the `embed_client` parameter, attribute, and the `EmbeddingClient` import.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/memory/retriever.py`.

## Assumptions
- rg embed_client scripts tests tools: only the assignment (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`
### Procedure
- Modify: remove the `embed_client` parameter, attribute, and the `EmbeddingClient` import.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `HybridRetriever` has no `embed_client` parameter or attribute, and the factory passes none.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -n 'embed_client' scripts/agent/memory/retriever.py` finds nothing and mypy passes.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235107_memory002_remove-unused-retriever-client.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002331_memory002_remove-unused-retriever-client.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003855
- **Related target files**: `scripts/agent/memory/retriever.py`
