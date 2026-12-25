## Goal
- Register the component-mandatoriness registry as `functional-requirement` so that it agrees with the Resolution Matrix, and close Known Issue MCP-004.

## Priority
Low

## Scope
- **In-Scope**: the claim type of the `mcp.component-mandatoriness` entry; removal of the MCP-004 header question and inventory entry.
- **Out-of-Scope**: the Resolution Matrix, ADR-004, other canonical-source entries, registry entries and fields, a new checker.
- **Dependencies**: The MCP-003 removal Plan edits the same header comment and inventory and goes first.
  - **Depends on**: plans/20261225-104915_mcp003_failure-category-decision.md | phase all | edit order on the shared header comment and inventory

## Background
- `config/documentation_canonical_sources.toml` registers the registry for `mcp.component-mandatoriness` with `claim_type = "security-policy"`. It is the only entry of that claim type (`grep -c security-policy config/documentation_canonical_sources.toml` gives 1).
- The `security-policy` row of the Resolution Matrix in `docs/00_governance/governance_01_documentation-policy.md` names only Accepted security ADRs as its canonical source kind.
- ADR-004 Decision Group 3 item 13 fixes the registry as the home of the approved classification of each MCP server.

## Problem
The canonical-source registry and the policy matrix describe the registry's authority differently. `tools/check_canonical_source_registry.py` accepts the current registration because it does not compare a source path with the matrix's canonical source kind. No runtime behavior depends on the difference.

## Reason for Change
The change was chosen on 2026-12-25. MCP-004 stays open until it is applied. Nothing else makes it time-sensitive.

## Implementation Intent
Decision (2026-12-25, instruction of the requester): change the claim type to `functional-requirement`, whose canonical source kind already includes a Canonical Source Registry entry.

## Requirements
- `REQ-001`: The `mcp.component-mandatoriness` entry has `claim_type = "functional-requirement"` and keeps its other values.
- `REQ-002`: The active inventory and the registry header no longer mention MCP-004.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `config/documentation_canonical_sources.toml` | Modify `claim_type` of the `mcp.component-mandatoriness` entry. | The current type's matrix row does not allow the registry as a source. | REQ-001 / AC-1 | `config/documentation_canonical_sources.toml`: `claim_type = "security-policy"` (checked in Step 3) | N/A: checker `tools/check_canonical_source_registry.py` | Verified |
| `registry/component_mandatoriness.yaml` | Modify the header comment to drop the open-question text. | The comment names MCP-004 as open. | REQ-002 / AC-2 | `registry/component_mandatoriness.yaml`: header text `registry's authority is documented (MCP-004)` (checked in Step 3) | `tests/shared/test_component_mandatoriness.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: delete the MCP-004 entry. | A resolved item is not kept in the inventory. | REQ-002 / AC-2 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: `#### MCP-004` (checked in Step 3) | N/A: documentation checker | Verified |

### Direct route details
- `config/documentation_canonical_sources.toml`: location: the entry with `decision_target = "mcp.component-mandatoriness"`; method: replace `security-policy` with `functional-requirement`; validation: `uv run python tools/check_canonical_source_registry.py`
- `registry/component_mandatoriness.yaml`: location: header comment, the sentences that introduce the open Known Issues; method: delete them and keep the preceding classification statement; validation: `uv run pytest tests/shared/test_component_mandatoriness.py -q`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: location: the `#### MCP-004` entry; method: delete the whole entry; validation: `uv run python tools/check_issue_inventory_conformance.py`

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Defines the matrix rows for both claim types | REQ-001 |
| `tools/check_canonical_source_registry.py` | Defines the accepted claim types and entry rules | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the entry has `claim_type = "functional-requirement"` and both canonical-source checkers pass.
- `AC-2` (`REQ-002`): `rg -n "MCP-004" docs registry config` finds nothing and the inventory conformance check passes.

## Tests
- `REQ-001`, `REQ-002`: the checkers and the registry loader test in the Validation plan; no new test, because no code branch is added.

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`: the MCP-004 entry is removed (`REQ-002`).

## Assumptions
- Overlaps with the Frozen Plans ctxasm001, cmdrm001, and sqlres001 (inventory) are compatible: they change AGENT-014 or append a Part 2 entry.
- The overlap with the MCP-003 removal Plan is a sequencing dependency, recorded in Scope.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The MCP-003 removal Plan is not yet implemented. | Its completed Execution Status | Implement it first, then re-read the header comment and the inventory | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `config/documentation_canonical_sources.toml` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `registry/component_mandatoriness.yaml` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- `functional-requirement` passes the checker rules for a non-ADR source; `architecture-decision` would require a `## Status` section.
- No other code reads this entry's claim type (`rg -n "mcp.component-mandatoriness|security-policy" config tools tests scripts`: the checker's vocabulary only).
- Predictable fallout: not affected: no code, inventory count, tool, or generated block changes.

## Implementation steps
1. **Phase 1: Change the registration**
   - [ ] Replace the claim type in `config/documentation_canonical_sources.toml` (REQ-001).
2. **Phase 2: Close the Known Issue**
   - [ ] Delete the header question in `registry/component_mandatoriness.yaml` (REQ-002).
   - [ ] Delete the MCP-004 entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (REQ-002).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the Validation plan commands (REQ-001, REQ-002).
   - [ ] Hand off deployment of `config/` and `registry/` to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Canonical-source registry | Checker | `uv run python tools/check_canonical_source_registry.py` | Pass | Pass |
| Canonical-source conflicts | Checker | `uv run python tools/check_canonical_source_conflicts.py` | Exit 0 | Exit 0 |
| Inventory | Conformance | `uv run python tools/check_issue_inventory_conformance.py` | Pass | Pass |
| Registry loader | Unit | `uv run pytest tests/shared/test_component_mandatoriness.py -q` | All pass | Pass |
| All targets | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: the working tree holds another task's uncommitted changes; hand off to the implementer |

## Risks
- **Risk**: an implementation before the MCP-003 removal conflicts on the header comment → **Mitigation**: the `Depends on` bullet; re-read both files first.
- **Risk**: the new claim type reads as a change of authority → **Mitigation**: only the type changes; ADR-004 item 13 still fixes the registry as the home of the classification.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the registration | Completed | — | — |  |
| 2 | Close the Known Issue | Completed | — | — |  |
| 3 | Deployment and verification | Completed | — | — | Validation run (checkers, loader test, gates pass). Deploy of config/ and registry/ not run: handed off to the user (skills/deploy). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-104535_mcp004_registry-claim-type-reconciliation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-105037
- **Evidence revision**: fbc6c071a8bb2762fc56e36a96c21f3d23f65b45
- **Related target files**: `config/documentation_canonical_sources.toml`, `registry/component_mandatoriness.yaml`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `config/documentation_canonical_sources.toml` | 1 | AC-1 | Canonical-source checkers | Explicit in issue |
| REQ-002 | Required Changes | `registry/component_mandatoriness.yaml` | 2 | AC-2 | `tests/shared/test_component_mandatoriness.py` | Explicit in issue |
| REQ-002 | Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 2 | AC-2 | Inventory conformance check | Explicit in issue |
