## Goal
The generator fixture registry carries no `failure_category` (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/tools/test_generate_reference_table.py` only.
- Out of scope: any other file of the Plan.

## Assumptions
- The Plan text matches the repository (checked in plan-to-implementation-procedure Step 3a).

- Overlap with Plan mcp004 (`plans/20261225-105037_mcp004_registry-claim-type-reconciliation.md`) on the registry header comment and the inventory: a sequencing dependency; this Plan goes first.
- Overlaps with the Frozen Plans taudit001 (generator tests), sqlres001 (inventory append), ctxasm001 and cmdrm001 (inventory): compatible, as the Plan's Assumptions record.

## Design decisions
- Fixtures follow the schema.

## Alternatives considered
N/A: the removal is decided in the Plan (2026-12-25).

## Implementation
### Target file
`tests/tools/test_generate_reference_table.py`
### Procedure
1. Delete the two `failure_category` lines of the `alpha` and `beta` fixture entries.
### Method
Plain deletion inside the fixture string.
### Details
Overlap with Plan taudit001 (a decorator on another test) is compatible.

## Compatibility considerations
N/A: no replacement field and no shim; the registry, loader, schema, and manifest change in one commit.

## Security considerations
N/A: no startup behavior, classification, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_generate_reference_table.py -q`.

## Completion criteria
- No `failure_category` in the file; the tests pass.

## Out of Scope
Other target rows of the Plan; a replacement field.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124551 | 20261225-124551 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124551 | 20261225-124551 |  |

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
- **Requirement ID**: REQ-001 (fixture registry)
- **Source issue**: issues/20261225-104155_mcp003_failure-category-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-104915_mcp003_failure-category-decision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-121850
- **Related target files**: `tests/tools/test_generate_reference_table.py`
