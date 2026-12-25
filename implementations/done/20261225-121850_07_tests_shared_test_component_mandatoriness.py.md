## Goal
The loader tests drop the field and pin the unknown-field rejection (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/shared/test_component_mandatoriness.py` only.
- Out of scope: any other file of the Plan.

## Assumptions
- The Plan text matches the repository (checked in plan-to-implementation-procedure Step 3a).

- Overlap with Plan mcp004 (`plans/20261225-105037_mcp004_registry-claim-type-reconciliation.md`) on the registry header comment and the inventory: a sequencing dependency; this Plan goes first.
- Overlaps with the Frozen Plans taudit001 (generator tests), sqlres001 (inventory append), ctxasm001 and cmdrm001 (inventory): compatible, as the Plan's Assumptions record.

## Design decisions
- Neutral field name so the test survives future field removals.

## Alternatives considered
N/A: the removal is decided in the Plan (2026-12-25).

## Implementation
### Target file
`tests/shared/test_component_mandatoriness.py`
### Procedure
1. Remove `"failure_category"` from `_NONEMPTY_FIELDS` and from `_valid_entry`.
2. Remove the `failure_category="n/a"` argument in `test_frozen_map_rejects_mutation`.
3. Add a `_add_unknown_field` (new) transform and an `unknown-field` case to `test_malformed_single_entry_rejected` expecting `has unknown field`.
### Method
The transform sets a neutral field name (`entry["unrecognised_field"] = "x"`); the match string is `unknown field`.
### Details
Keep the existing three cases unchanged.

## Compatibility considerations
N/A: no replacement field and no shim; the registry, loader, schema, and manifest change in one commit.

## Security considerations
N/A: no startup behavior, classification, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/shared/test_component_mandatoriness.py -q`.

## Completion criteria
- The unknown-field case passes (it pins the existing rejection, so it is not a red-green case) and all other cases pass.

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
- **Requirement ID**: REQ-001, REQ-002 (fixtures and unknown-field case)
- **Source issue**: issues/20261225-104155_mcp003_failure-category-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-104915_mcp003_failure-category-decision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-121850
- **Related target files**: `tests/shared/test_component_mandatoriness.py`
