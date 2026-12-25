## Goal
Modify `FtsRetriever.search` and `HybridRetriever.search`: remove repeated content from the lexical, vector and merged lists before each cap.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`
### Procedure
1. Modify `FtsRetriever.search` and `HybridRetriever.search`: remove repeated content from the lexical, vector and merged lists before each cap.
### Method
Events with identical content take several slots.
### Details
- `REQ-002`: `HybridRetriever.search` MUST return at most one hit per content, keeping the highest ranked one, and MUST apply this before `limit`. Content is compared after collapsing whitespace.
- `REQ-003`: the duplicate search of ingestion (`knn_search`) MUST stay unchanged.

### Companion test files
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: Modify: add de-duplication cases for the text and hybrid paths.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_retriever.py -q`.

## Completion criteria
- `REQ-002`, `REQ-003` / `AC-1`, `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125659 | 20261225-125659 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125659 | 20261225-125659 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125659 | 20261225-125659 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125659 | 20261225-125659 |  |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261224-211816_ltm004_memory-injection-content-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095733_ltm004_memory-injection-content-quality.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123420
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`
