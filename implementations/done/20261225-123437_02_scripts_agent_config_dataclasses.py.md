## Goal
Modify `MemoryConfig`: add `memory_recall_unscoped` (new), default true, and call its validator with the other memory validators.

## Scope
**Release unit**: scoping

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`
### Procedure
1. Modify `MemoryConfig`: add `memory_recall_unscoped` (new), default true, and call its validator with the other memory validators.
### Method
The switch needs a field.
### Details
- `REQ-004`: rows with an empty repository MUST stay recallable in every repository while `memory_recall_unscoped` (new) is true (the default) and MUST be excluded when it is false. No stored row is changed or deleted.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_config_dataclasses.py -q`.

## Completion criteria
- `REQ-004` / `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-130442 | 20261225-130442 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-130442 | 20261225-130442 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-130442 | 20261225-130442 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-130442 | 20261225-130442 |  |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100148_ltm008_memory-repository-scoping.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123437
- **Related target files**: `scripts/agent/config_dataclasses.py`
