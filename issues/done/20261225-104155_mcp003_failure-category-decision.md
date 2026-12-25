# Remove `failure_category` from the component-mandatoriness registry

## Priority
Medium

## Summary
Resolve Known Issue MCP-003 by removing the `failure_category` field from the component-mandatoriness registry, its loader, its manifest schema, and its generated manifest. Then remove MCP-003 from the active inventory.

## Background
- All 10 registry entries carry `failure_category: safety-integrity` (`grep -c "failure_category: safety-integrity" registry/component_mandatoriness.yaml` gives 10).
- ADR-004 (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`) Decision Group 2 item 4 classifies failures into safety/integrity failures and availability failures. Item 5 lists a server security-posture `FAILED` result as safety/integrity. Item 7 says availability failures may include MCP server unavailability.
- The repository owner instruction of 2026-11-10 (option B, ADR-004 Group 7 applicability note) set every component to `required`. It did not cover `failure_category` (MCP-003 Current Description).
- `issues/done/20261123-104602_gov003_mandatoriness-assessment-registry.md` and its plan narrowed MCP-003 to this question and left it for the maintainer.

## Problem
- `failure_category` is a per-component field, while ADR-004 classifies failures, and one MCP server can fail in either kind.
- ADR documents do not mention the field (`rg -n "failure_category" docs/10_adr` finds nothing), so its meaning has no recorded definition.
- No runtime decision reads the value: under `scripts/`, only the loader validates it as a non-empty string (`rg -n "failure_category" scripts`; the other hit is a docstring).
- A reader can conclude that MCP server unavailability is a safety/integrity failure, or that the registry contradicts ADR-004 item 7.

## Reason for Change
The removal was chosen on 2026-12-25. MCP-003 stays open until it is applied. No startup behavior depends on the field, so nothing else makes it time-sensitive.

## Implementation Intent
Decision (2026-12-25, instruction of the issue requester): remove the field. Failure kind is a property of a failure, as ADR-004 defines it, not of a component.

Remove the field everywhere it is declared, validated, generated, or tested, in one change. `classification` and `startup_consequence` stay unchanged. ADR-004 decision text does not change.

## Target Files or Areas
- `registry/component_mandatoriness.yaml`
- `registry/manifests/component_mandatoriness.yaml` (generated)
- `schemas/contract_manifest.json`
- `scripts/shared/component_mandatoriness.py`
- `scripts/agent/startup_validation.py` (docstring only)
- `tools/generate_reference_table.py`
- `tests/shared/test_component_mandatoriness.py`, `tests/tools/test_generate_reference_table.py`, `tests/agent/test_startup_validation.py`, `tests/agent/test_production_config_validator.py`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

## Required Changes
- Remove `failure_category` from all 10 registry entries.
- Remove the field from the loader's entry fields, the classification dataclass, and entry normalization.
- Remove the field from the manifest builder and from `schemas/contract_manifest.json`.
- Regenerate the manifest with `tools/generate_reference_table.py`; do not hand-edit it.
- Remove the `failure_category` mention from the docstring in `scripts/agent/startup_validation.py`.
- Remove the field from test fixtures. Leave `test_rag_check_failure_category` in `tests/agent/test_startup_validation.py` unless it depends on the registry field.
- Remove the MCP-003 question from the registry header comment and keep the MCP-004 one.
- Remove the MCP-003 entry from the active inventory; a resolved item is not kept with a closed status.
- Remove `MCP-003` from the `Related` field of MCP-004.

## Constraints
- Startup behavior does not change.
- The loader rejects a missing or unknown entry field, so the registry, loader, and test fixtures change in the same commit.
- ADR-004 is not amended and no Approval Record entry is added.

## Acceptance Criteria
- `rg -n "failure_category" registry schemas tools docs` finds no reference.
- `rg -n "failure_category" scripts tests` finds only names unrelated to the registry field.
- `classification` and `startup_consequence` of all 10 entries are unchanged.
- `rg -n "MCP-003" docs registry config` finds no reference.
- `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_issue_inventory_conformance.py` pass.
- `uv run python tools/run_validation_gates.py` passes for the changed files.

## Testing Expectations
- Run `tests/shared/test_component_mandatoriness.py`, `tests/tools/test_generate_reference_table.py`, `tests/agent/test_startup_validation.py`, and `tests/agent/test_production_config_validator.py`.
- Confirm that an existing test still covers rejection of an unknown entry field; add one with a neutral field name if none does.

## Documentation Impact
Documentation must be updated: remove the resolved Known Issue. The `agent_08_04` table does not show the field. Do not add field tables or implementation references.

## Out of Scope
- MCP-004 (registry authority and placement), except removing its `Related` reference to MCP-003.
- Changing any server's `required` or `classification` value.
- Changing the RAG consistency classification of ADR-004 item 7 (approved 2026-12-06).

## Dependencies
N/A: none. No open issue or plan overlaps.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
- Remove the field only; do not add a replacement field.
- Do not edit generated blocks or manifests by hand.
- Do not change startup validation logic or ADR text.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-104155
- **Related target files**: `registry/component_mandatoriness.yaml`, `registry/manifests/component_mandatoriness.yaml`, `schemas/contract_manifest.json`, `scripts/shared/component_mandatoriness.py`, `scripts/agent/startup_validation.py`, `tools/generate_reference_table.py`, `tests/shared/test_component_mandatoriness.py`, `tests/tools/test_generate_reference_table.py`, `tests/agent/test_startup_validation.py`, `tests/agent/test_production_config_validator.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
