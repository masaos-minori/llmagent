## Goal

Make the dedup gate decision outcome-based and reconciliation-routed.

## Scope
**Release unit**: D transport propagation

Phase 5 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 11): Modify: refuse dispatch for a call whose outcome is in the no-auto-retry set and route it to reconciliation instead of replay after a Writer outage.

## Assumptions

- Baseline (2026-12-04): `dedup_unreplayable` docstring lines 42-43, `outcome_unknown` handling lines 262-290.

## Design decisions

- The gate already refuses terminal and uncertain outcomes; the change is the outcome-based rule and the reconciliation routing.

## Alternatives considered

N/A: a shape-based decision cannot name the no-auto-retry set.

## Implementation
### Target file
`scripts/mcp_servers/dedup_gate.py`

### Procedure
Read `NO_AUTO_RETRY_OUTCOMES` in the gate decision and route a hit to reconciliation.

### Method
Keep the existing terminal refusals; add the outcome lookup through the shared definition.

### Details
The gate runs at the transport boundary with `scripts/mcp_servers/dispatch.py` (Plan row 12).



## Compatibility considerations

The gate is read at the call boundary for all ten servers.

## Security considerations

Fail-closed per ADR-018 INV-04.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- Full validation per `rules/toolchain.md`.
- Deployment: the ten MCP binaries are rebuilt by `deploy/build_binaries.sh`, so the rebuild and the service restart must be verified after Phase 5.

## Completion criteria

A no-auto-retry outcome is refused at the gate and routed to reconciliation.

## Out of Scope

The reconciliation evidence rule, which `UNK-06` files as Needs Confirmation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the tests named by Related Tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-003, REQ-007; AC-4, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`
