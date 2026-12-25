## Goal
Modify the relation clause of the protection predicate: `evidence_of` only.

## Scope
**Release unit**: lifecycle

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/db/episodic_retention.py`
### Procedure
1. Modify the relation clause of the protection predicate: `evidence_of` only.
### Method
Every relation blocks deletion.
### Details
- `REQ-005`: retention MUST treat only `evidence_of` relations as protecting. State, importance and age rules stay unchanged.

### Companion test files
- `tests/db/test_episodic_retention.py`
  - Procedure: Modify: add cases for resolved rows linked by `duplicate_of` and `resolution_of`, and for orphan relations.
  - Validation: `uv run pytest tests/db/test_episodic_retention.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/db/test_episodic_retention.py -q`.

## Completion criteria
- `REQ-005` / `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-132903 | 20261225-132903 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-132903 | 20261225-132903 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-132903 | 20261225-132903 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-132903 | 20261225-132903 |  |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261224-211818_ltm006_memory-update-and-forgetting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100716_ltm006_memory-update-and-forgetting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-124144
- **Related target files**: `scripts/db/episodic_retention.py`, `tests/db/test_episodic_retention.py`
