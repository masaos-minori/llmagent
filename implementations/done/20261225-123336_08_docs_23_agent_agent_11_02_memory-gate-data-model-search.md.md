## Goal
Modify the FTS5 section: segmented index and query, two-character behaviour, rebuild.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
### Procedure
1. Modify the FTS5 section: segmented index and query, two-character behaviour, rebuild.
### Method
It describes the FTS index without segmentation.
### Details
- `REQ-006`: the documentation MUST record the tokenization decision, the two-character behaviour, and the rebuild step.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
- `REQ-006` / `AC-6` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125424 | 20261225-125424 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125424 | 20261225-125424 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125424 | 20261225-125424 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125424 | 20261225-125424 |  |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261224-211814_ltm002_japanese-memory-text-search.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095534_ltm002_japanese-memory-text-search.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123336
- **Related target files**: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
