## Goal
Modify by regenerating.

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
`registry/manifests/config_ownership.yaml`
### Procedure
1. Modify by regenerating.
### Method
A field is added.
### Details
- `REQ-006`: the documentation and generated manifests MUST describe the scoping and the new setting.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_generate_reference_table.py -q`.

## Completion criteria
- `REQ-006` / `AC-6` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-130545 | 20261225-130545 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-130545 | 20261225-130545 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-130545 | 20261225-130545 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-130545 | 20261225-130545 |  |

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
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100148_ltm008_memory-repository-scoping.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123437
- **Related target files**: `registry/manifests/config_ownership.yaml`
