## Goal
Modify the persist path: skip superseded rows in the dedup index, reopen on repeat, filter near duplicates by type, and link failures when a resolution is persisted.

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
`scripts/agent/memory/ingestion.py`
### Procedure
1. Modify the persist path: skip superseded rows in the dedup index, reopen on repeat, filter near duplicates by type, and link failures when a resolution is persisted.
### Method
The lifecycle rules act at write time.
### Details
- `REQ-001`: when a `resolution` event is stored or matches a stored one, an unresolved failure of the same repository and session MUST be marked `resolved` with a `resolution_of` relation if its normalized content equals the resolution's, or if it is the only distinct unresolved failure of that session. Otherwise nothing changes. The rows it supersedes are resolved with it.
- `REQ-002`: a near-duplicate `duplicate_of` relation MUST be written only between events of the same type.
- `REQ-004`: exact-hash dedup MUST ignore superseded rows, so a restated older statement becomes the newest one. An exact repeat of a resolved failure MUST set it back to `unresolved`.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_layer.py -q`.

## Completion criteria
- `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-2`, `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-132853 | 20261225-132853 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-132853 | 20261225-132853 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-132853 | 20261225-132853 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-132853 | 20261225-132853 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261224-211818_ltm006_memory-update-and-forgetting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100716_ltm006_memory-update-and-forgetting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-124144
- **Related target files**: `scripts/agent/memory/ingestion.py`
