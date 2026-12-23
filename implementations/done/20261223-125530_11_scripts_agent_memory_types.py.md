## Goal
The module no longer exists (REQ-001).

## Scope
**Release unit**: types-merge
- In scope: `scripts/agent/memory/types.py`.
- Out of scope: `enums.py` and `exceptions.py`.

## Assumptions
- Owner decision: approve the merge of the two types into `embedding_client.py`, adopted under the owner's standing instruction recorded in the Plan Design.
- `ingestion.py` already takes both names from `embedding_client` and needs no change.

## Design decisions
- Move the two types into their only producer and delete the one-importer module (ADR-019 candidate).

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected option B.

## Implementation
### Target file
`scripts/agent/memory/types.py`

### Procedure
Delete `scripts/agent/memory/types.py` after documents 2 to 10 land.

### Method
Delete the file.

### Details
`git rm` is not needed; remove the file. Afterwards `rg -n "memory\.types|memory/types\.py" scripts tests tools registry` prints nothing once the regenerated manifest lands (row 13).

### Companion test files
- `tests/agent/memory/test_memory_types.py`
  - Procedure: Replace `from agent.memory.types import EmbeddingResult` with an import from `agent.memory.embedding_client` and correct the module docstring path `agent/memory/types.py` to `agent/memory/embedding_client.py`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_types.py -q -p no:randomly`: pass.

## Compatibility considerations
No production importer remains after document 10.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run lint-imports`: 10 kept.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: `types.py` is gone.

## Out of Scope
- `enums.py` and `exceptions.py`.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-003122_memref008_merge-memory-types-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025508_memref008_merge-memory-types-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-125530
- **Related target files**: `scripts/agent/memory/types.py`, `tests/agent/memory/test_memory_types.py`
