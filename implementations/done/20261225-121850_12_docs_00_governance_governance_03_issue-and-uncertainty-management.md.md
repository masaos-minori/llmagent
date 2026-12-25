## Goal
The active inventory no longer holds MCP-003 and its references (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` only.
- Out of scope: any other file of the Plan.

## Assumptions
- The Plan text matches the repository (checked in plan-to-implementation-procedure Step 3a).

- Overlap with Plan mcp004 (`plans/20261225-105037_mcp004_registry-claim-type-reconciliation.md`) on the registry header comment and the inventory: a sequencing dependency; this Plan goes first.
- Overlaps with the Frozen Plans taudit001 (generator tests), sqlres001 (inventory append), ctxasm001 and cmdrm001 (inventory): compatible, as the Plan's Assumptions record.

## Design decisions
- A resolved item is not kept in the inventory.

## Alternatives considered
N/A: the removal is decided in the Plan (2026-12-25).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
1. Delete the whole `#### MCP-003` entry.
2. In the `#### MCP-004` entry, change `- **Related:** MCP-003, `config/documentation_canonical_sources.toml`` to name only the config file.
### Method
Keep one blank line between entries.
### Details
Do not edit the MCP-004 entry otherwise (Plan mcp004 deletes it). Re-read the file first: Plan sqlres001 appends a Part 2 entry.

## Compatibility considerations
N/A: no replacement field and no shim; the registry, loader, schema, and manifest change in one commit.

## Security considerations
N/A: no startup behavior, classification, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_issue_inventory_conformance.py`; `uv run python tools/check_known_deviation_sync.py`; `rg -n MCP-003 docs registry config` finds nothing.

## Completion criteria
- No `MCP-003` under `docs`, `registry`, `config`; the conformance check passes.

## Out of Scope
Other target rows of the Plan; a replacement field.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124551 | 20261225-124551 |  |
| 2 | Run the documentation checkers named in the Validation plan | Completed | 20261225-124551 | 20261225-124551 |  |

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
- **Requirement ID**: REQ-004 (inventory)
- **Source issue**: issues/20261225-104155_mcp003_failure-category-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-104915_mcp003_failure-category-decision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-121850
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
