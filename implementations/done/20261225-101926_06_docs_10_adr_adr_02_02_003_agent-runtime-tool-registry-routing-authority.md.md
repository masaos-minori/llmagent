## Goal
Record in ADR-003 the registry snapshot restore, the approval order, and the configuration tool-name validation as pending amendments (`REQ-005`: Decision Details 9, 13, 15 and INV-04).

## Scope
**Release unit**: pending-amendment ledger
Phase 3 of the Plan; changes decision text, so it is written in the pending form and tracked by AAL-056.

## Assumptions
- `## Status` stays `Accepted`; the implementer writes no approval text, approver, or date, and the pending bullet is the only Approval Record edit (governance_01 "ADR Pending Amendment Form").
- The ledger entry (document 01 of this Plan, Phase 1) exists before this document is applied; they are committed together (release unit).
- `RuntimeToolRegistry.restore_policy()` is called only from `scripts/agent/services/config_service_sync.py:113` (`rg -n "restore_policy" scripts`, checked in Step 3).
- Approval runs before routing: `run_approval_checks` is invoked from the approval gate (`scripts/agent/tool_runner.py:574`), and `ToolRouteResolver.resolve` is called only from `ToolExecutor._raw_execute` (checked in Step 3).
- The three validators read `get_registry()` at `scripts/agent/production_config_validator.py:50`, `scripts/agent/services/config_validators.py:297` and `scripts/agent/config_builders.py:149`, none for routing (checked in Step 3).

## Design decisions
- Four small text edits in one document, one pending bullet and one ledger entry, because all four edits describe the registry and approval boundary of the same ADR.
- Describe the implemented order instead of changing it.

## Alternatives considered
Rejected: leave the behavior undocumented (a later reviewer reports a false violation), or change the code to match the ADR (see the Plan's Design "Rejected" list).

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
1. Re-read Decision Details 9, 13, 15, INV-04 (lines 104, 122, 132, 312) and the end of the Approval Record (line 463).
2. Apply the four text edits and add the pending bullet.

### Method
Exact-string replacement or append; keep each Decision Detail's line wrapping.

### Details
- Decision Detail 9: append after `the tier each entry carries remains the value its producer declared.`: ``RuntimeToolRegistry.restore_policy()` is the only other mutation: it reattaches, in one assignment, the mapping captured by the paired snapshot before `apply_policy()` ran, so a failed configuration reload leaves the previous mapping in force. It applies no policy and creates no entry.`
- Decision Detail 13: replace `applied after Routing is resolved (risk can vary with arguments)` with `applied once per call before dispatch (`agent/tool_approval.py`), from the call arguments and the `RuntimeToolRegistry` classification of the Tool (risk can vary with arguments); it is independent of Routing resolution, which `ToolExecutor` performs later`.
- Decision Detail 15: append after `(Decision Detail #3, INV-02).`: `The static `ToolRegistry` may also be read to check that configured Tool names (for example `disabled_tools`) are registered, in `agent/production_config_validator.py`, `agent/services/config_validators.py` and `agent/config_builders.py`, which run before Discovery; this makes no Routing decision.`
- INV-04: replace `input data for tests, documentation generation, and startup Drift validation (`shared/tool_routing_validation.py`)` with `input data for tests, documentation generation, startup Drift validation (`shared/tool_routing_validation.py`), and configured Tool-name validation`.
- Approval Record: after the last `Current Decision Approval` bullet (line 463), add: `- **Current Decision Approval (pending)**: ADR-003 Decision Details 9, 13, 15 and INV-04 name `RuntimeToolRegistry.restore_policy()` as the only mutation besides `apply_policy()`, state that Approval is decided per call before dispatch and independent of Routing resolution, and permit the static `ToolRegistry` to be read for configured Tool-name validation, as the code already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-056.`

## Compatibility considerations
N/A: documentation only; INV-02 and the routing authority are unchanged

## Security considerations
N/A: documentation only; the pending text describes existing behavior and changes no control

## Rollback considerations
N/A: revert the commit; withdrawal of pending text follows governance_01 "Reading an Accepted ADR with Pending Amendments"

## Validation plan
- `uv run python tools/check_adr_structure.py` (the pending bullet resolves its ledger entry), `tools/check_adr_reference.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_authority.py`, `tools/check_known_deviation_sync.py`.
- `uv run pytest tests/shared/test_route_resolver.py -q` (routing authority tests still pass).
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Decision Details 9, 13, 15 and INV-04 carry the four edits; one pending bullet cites `AAL-056`; `## Status` is `Accepted`; the checkers pass.

## Out of Scope
- Changing the approval order, `restore_policy()` or the validators; INV-02's `ValueError` wording; approving the bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the four text edits and add the pending bullet | Completed | 20261225-103612 | 20261225-103612 | Files: docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md. |
| 2 | Run the ADR checkers, the routing tests and the documentation gates | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
