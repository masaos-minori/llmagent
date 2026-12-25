# Register the component-mandatoriness registry as `functional-requirement`

## Priority
Low

## Summary
Resolve Known Issue MCP-004 by changing the `claim_type` of the `mcp.component-mandatoriness` entry in `config/documentation_canonical_sources.toml` from `security-policy` to `functional-requirement`. Then remove MCP-004 from the active inventory.

## Background
- `config/documentation_canonical_sources.toml` registers the registry for `mcp.component-mandatoriness` with `claim_type = "security-policy"`. It is the only entry of that claim type (`grep -c security-policy config/documentation_canonical_sources.toml` gives 1).
- The `security-policy` row of the Resolution Matrix in `docs/00_governance/governance_01_documentation-policy.md` names only Accepted security ADRs as its canonical source kind.
- ADR-004 Decision Group 3 item 13 fixes the registry as the home of the approved classification of each MCP server.

## Problem
The canonical-source registry and the policy matrix describe the registry's authority differently. `tools/check_canonical_source_registry.py` accepts the current registration because it does not compare a source path with the matrix's canonical source kind. No runtime behavior depends on the difference.

## Reason for Change
The change was chosen on 2026-12-25. MCP-004 stays open until it is applied. Nothing else makes it time-sensitive.

## Implementation Intent
Decision (2026-12-25, instruction of the issue requester): change the claim type to `functional-requirement`. The canonical source kind of that matrix row already includes a Canonical Source Registry entry, so the Resolution Matrix and `governance_01` stay unchanged.

The registry's location and content do not change.

## Target Files or Areas
- `config/documentation_canonical_sources.toml`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `registry/component_mandatoriness.yaml` (header comment only)

## Required Changes
- Set `claim_type = "functional-requirement"` on the `mcp.component-mandatoriness` entry; keep its other values.
- Remove the MCP-004 question from the registry header comment.
- Remove the MCP-004 entry from the active inventory; a resolved item is not kept with a closed status.
- Remove any remaining reference to MCP-004 in the inventory.

## Constraints
- `governance_01` and ADR-004 are not amended.
- Do not write an approval that was not given.
- Startup behavior does not change.

## Acceptance Criteria
- The `mcp.component-mandatoriness` entry has `claim_type = "functional-requirement"`.
- `rg -n "MCP-004" docs registry config` finds no reference.
- `uv run python tools/check_canonical_source_registry.py`, `uv run python tools/check_canonical_source_conflicts.py`, and `uv run python tools/check_issue_inventory_conformance.py` pass.
- `uv run python tools/run_validation_gates.py` passes for the changed files.

## Testing Expectations
Not required beyond the checkers above: the change touches registration, documentation, and a comment only.

## Documentation Impact
Documentation must be updated: only the removal of the resolved Known Issue.

## Out of Scope
- Classification values and fields of the registry, including `failure_category`.
- The Resolution Matrix and other canonical-source entries.
- Adding a checker that compares source paths with the matrix.

## Dependencies
- `issues/20261225-104155_mcp003_failure-category-decision.md`: this issue depends on it for edit order only. Both change the registry header comment and the inventory, so resolve that one first. Re-verify this issue against current files afterward.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
- Change only the claim type, the header comment, and the inventory entry.
- Do not edit `governance_01`, the registry entries, or the checkers.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-104535
- **Related target files**: `config/documentation_canonical_sources.toml`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `registry/component_mandatoriness.yaml`
