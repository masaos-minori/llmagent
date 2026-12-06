## Goal

Make the dedup gate decision outcome-based and reconciliation-routed.

## Scope
**Release unit**: D transport propagation

Phase 5 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 11): Modify: refuse dispatch for a call whose outcome is in the no-auto-retry set and route it to reconciliation instead of replay after a Writer outage.

## Assumptions

- Baseline (2026-12-04): `dedup_unreplayable` docstring lines 42-43, `outcome_unknown` handling lines 262-290.
- Correction (re-measured 2026-12-06, HEAD `7df285b9c3aa`): the docstring lines are 43-44 and the `outcome_unknown` branch starts at line 268 and runs past line 296. The branch decides from `acq.status`, the durable store's acquisition result, not from a write-outcome value, so the outcome-based rule must read `NO_AUTO_RETRY_OUTCOMES` against the value the transport carries (`CallToolResult.write_outcome`), which is available at this boundary.
- Correction (2026-12-06, re-verified against current source): the earlier claim that no writer produces `reconciliation_required` is stale. The acquisition path returns it (`scripts/shared/mcp_dedup_claim.py` lines 181, 190) and the gate reports it through `_refusal_interrupted()` (`scripts/mcp_servers/dedup_gate.py` lines 134-173); the ledger derives the persisted flag from `agent_state_for()` (`scripts/shared/mcp_dedup_ledger.py` line 310). So "route to reconciliation" is a boundary report through the existing reconciliation refusal, not a durable write, and no owner decision is needed for this row. The outcome name at the gate boundary is `acq.status`, whose member `outcome_unknown` is also a member of `NO_AUTO_RETRY_OUTCOMES`; `applied_audit_failed` is not reachable as an acquisition status today because the durable row has no outcome column, so the rule reads the set through the shared constant and covers it when a writer lands.
- Finding (2026-12-06): the retryable branch dispatched the handler as a degraded call with the `store_error` marker, which conflicts with AC-4 for a member of the no-auto-retry set; the change replaces it with the outcome-based refusal routed to reconciliation for every retry class. The assertion in `tests/mcp_servers/test_mcp_dispatch.py` `test_attempt_cap_outcome_unknown_matrix` (frozen row 17, the file row 17 owns) reports the old behavior, so this row's targeted run leaves one allowed red state attributed to row 17.

## Design decisions

- The gate already refuses terminal and uncertain outcomes; the change is the outcome-based rule and the reconciliation routing.
- Routing to reconciliation is reported through the existing reconciliation refusal (`_refusal_interrupted()`): `error_type="dedup_unreplayable"`, `dedup_state="reconciliation_required"`, handler not executed, and the stored row is not mutated (AC-3).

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-173312 | 20261206-173312 | Applied the outcome-based rule at the acquisition branch: a member of NO_AUTO_RETRY_OUTCOMES is refused for every retry class and routed to reconciliation through the existing refusal. Files: scripts/mcp_servers/dedup_gate.py |
| 2 | Run the tests named by Related Tests per Validation plan | Completed | 20261206-173312 | 20261206-191205 | Allowed red state resolved by row 17 assertion update; tests/mcp_servers/test_mcp_dispatch.py 177/177 pass, and the full-suite end-of-batch run shows no other failure attributable to this row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-173312 | 20261206-191148 | End-of-batch run for release unit D. Full suite (section 7 filter, --cov): 17618 passed, 4 skipped, 1 failed. diff-cover on changed lines 100 percent. The single failure tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry is pre-existing, reproduced at HEAD 7df285b9c3aa with this cycle's doc edit stashed, so it is not attributed to this row. |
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
