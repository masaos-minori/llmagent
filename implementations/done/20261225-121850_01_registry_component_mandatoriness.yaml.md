## Goal
The registry declares no `failure_category` and no longer names MCP-003 (REQ-001, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `registry/component_mandatoriness.yaml` only.
- Out of scope: any other file of the Plan.

## Assumptions
- The Plan text matches the repository (checked in plan-to-implementation-procedure Step 3a).

- Overlap with Plan mcp004 (`plans/20261225-105037_mcp004_registry-claim-type-reconciliation.md`) on the registry header comment and the inventory: a sequencing dependency; this Plan goes first.
- Overlaps with the Frozen Plans taudit001 (generator tests), sqlres001 (inventory append), ctxasm001 and cmdrm001 (inventory): compatible, as the Plan's Assumptions record.

## Design decisions
- Edit lines only; the entry order and the other fields stay.

## Alternatives considered
N/A: the removal is decided in the Plan (2026-12-25).

## Implementation
### Target file
`registry/component_mandatoriness.yaml`
### Procedure
1. Delete the `failure_category: safety-integrity` line of each of the 10 entries.
2. Rewrite the header sentences about open Known Issues.
### Method
Header: keep the statement that every entry is classified required (ADR-004 Group 7); state that one question stays open as a Known Issue, where this registry's authority is documented (MCP-004). Delete the MCP-003 clause.
### Details
Check `rg -c "failure_category" registry/component_mandatoriness.yaml` is 0 afterwards. Do not touch any other field. The MCP-004 sentence is removed later by Plan mcp004.

## Compatibility considerations
N/A: no replacement field and no shim; the registry, loader, schema, and manifest change in one commit.

## Security considerations
N/A: no startup behavior, classification, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/shared/test_component_mandatoriness.py -q` after the loader row (seq 02) and the test row (seq 07) are done.

## Completion criteria
- No `failure_category` and no `MCP-003` in the file; `MCP-004` remains.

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
- **Requirement ID**: REQ-001, REQ-004 (drop the field and the MCP-003 question)
- **Source issue**: issues/20261225-104155_mcp003_failure-category-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-104915_mcp003_failure-category-decision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-121850
- **Related target files**: `registry/component_mandatoriness.yaml`
