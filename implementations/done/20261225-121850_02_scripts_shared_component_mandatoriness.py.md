## Goal
The loader neither requires nor stores `failure_category` (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/shared/component_mandatoriness.py` only.
- Out of scope: any other file of the Plan.

## Assumptions
- The Plan text matches the repository (checked in plan-to-implementation-procedure Step 3a).

- Overlap with Plan mcp004 (`plans/20261225-105037_mcp004_registry-claim-type-reconciliation.md`) on the registry header comment and the inventory: a sequencing dependency; this Plan goes first.
- Overlaps with the Frozen Plans taudit001 (generator tests), sqlres001 (inventory append), ctxasm001 and cmdrm001 (inventory): compatible, as the Plan's Assumptions record.

## Design decisions
- No new abstraction: the existing unknown-field rejection is the contract.

## Alternatives considered
N/A: the removal is decided in the Plan (2026-12-25).

## Implementation
### Target file
`scripts/shared/component_mandatoriness.py`
### Procedure
1. Remove `"failure_category"` from `_ENTRY_FIELDS`.
2. Remove the `failure_category: str` attribute from `ComponentClassification`.
3. Remove the `failure_category=_coerce_nonempty_str(...)` argument in `_normalize_entry`.
### Method
Plain deletions; the `extra` check in `_normalize_entry` then rejects an entry that still carries the field (REQ-002).
### Details
No import changes. `production_config_validator.py` and `startup_validation.py` do not read the attribute (Plan Design, checked in Step 3a).

## Compatibility considerations
N/A: no replacement field and no shim; the registry, loader, schema, and manifest change in one commit.

## Security considerations
N/A: no startup behavior, classification, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/shared/test_component_mandatoriness.py tests/agent/test_production_config_validator.py -q`; `uv run mypy scripts/shared/component_mandatoriness.py`.

## Completion criteria
- `rg -n failure_category scripts/shared` finds nothing; the loader tests pass.

## Out of Scope
Other target rows of the Plan; a replacement field.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124551 | 20261225-124551 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124551 | 20261225-124551 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124551 | 20261225-124551 |  |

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
- **Requirement ID**: REQ-001 (loader drops the field)
- **Source issue**: issues/20261225-104155_mcp003_failure-category-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-104915_mcp003_failure-category-decision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-121850
- **Related target files**: `scripts/shared/component_mandatoriness.py`
