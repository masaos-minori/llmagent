## Goal
The test module imports the embedding outcome types from `embedding_client` (REQ-002).

## Scope
**Release unit**: types-merge
- In scope: `tests/agent/memory/test_memory_vec_session.py`.
- Out of scope: Test assertions.

## Assumptions
- Owner decision: approve the merge of the two types into `embedding_client.py`, adopted under the owner's standing instruction recorded in the Plan Design.
- `ingestion.py` already takes both names from `embedding_client` and needs no change.

## Design decisions
- Move the two types into their only producer and delete the one-importer module (ADR-019 candidate).

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected option B.

## Implementation
### Target file
`tests/agent/memory/test_memory_vec_session.py`

### Procedure
Replace the `agent.memory.types` import with an import of the same names from `agent.memory.embedding_client`. This module was added after the Plan was frozen and is recorded as an added target row.

### Method
Edit the file.

### Details
Only the import line changes; keep the import block sorted (`uv run ruff check --fix`).

## Compatibility considerations
Behavior is unchanged: the type definitions, members, and fields are identical; only the import path changes.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_vec_session.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: no `agent.memory.types` import remains in the module.

## Out of Scope
- Test assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-130049 | 20261223-130049 | Implemented; gates and tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-130049 | 20261223-130049 | Implemented; gates and tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-130049 | 20261223-130049 | Implemented; gates and tests pass |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-003122_memref008_merge-memory-types-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025508_memref008_merge-memory-types-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-125530
- **Related target files**: `tests/agent/memory/test_memory_vec_session.py`
