## Goal
Modify `_build_memory_services`: pass the floor to the retriever.

## Scope
**Release unit**: relevance

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/factory.py`
### Procedure
1. Modify `_build_memory_services`: pass the floor to the retriever.
### Method
The retriever takes its parameters here.
### Details
- `REQ-001`: `HybridRetriever.search` MUST drop vector hits whose distance exceeds `memory_vector_max_distance`; the value `0` disables the floor. The code default is `0`; `config/agent.toml` sets the measured `1.0` with a comment naming the model. `knn_search` MUST NOT apply it.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Modify the configured-values case.
  - Validation: `uv run pytest tests/agent/test_agent_factory.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_agent_factory.py -q`.

## Completion criteria
- `REQ-001` / `AC-1` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-131801 | 20261225-131801 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-131801 | 20261225-131801 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-131801 | 20261225-131801 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-131801 | 20261225-131801 |  |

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
- **Source issue**: issues/20261224-211819_ltm007_memory-relevance-threshold.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100434_ltm007_memory-relevance-threshold.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123804
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`
