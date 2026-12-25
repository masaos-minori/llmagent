## Goal
- Remove the undefined `failure_category` field from the component-mandatoriness registry and close Known Issue MCP-003.

## Priority
Medium

## Scope
- **In-Scope**: removal of `failure_category` from the registry, loader, manifest builder, manifest schema, generated manifest, test fixtures, and one docstring; removal of the MCP-003 inventory entry and references.
- **Out-of-Scope**: MCP-004 except its `Related` reference to MCP-003; `classification`, `required`, startup behavior; ADR-004, including the RAG consistency classification; a replacement field.
- **Dependencies**: N/A: none. The MCP-004 work edits the same header comment and inventory and follows this Plan.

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
Decision (2026-12-25, instruction of the requester): remove the field. Remove it everywhere it is declared, validated, generated, or tested, in one phase, because the loader and the manifest schema reject an entry that does not match their field set.

## Requirements
- `REQ-001`: No registry entry, loader field, classification attribute, manifest builder, manifest schema property, or generated manifest declares `failure_category`.
- `REQ-002`: The loader rejects an entry that carries a field outside its field set, and a test pins this.
- `REQ-003`: `classification`, `startup_consequence`, and startup behavior are unchanged.
- `REQ-004`: The active inventory and the registry header no longer mention MCP-003.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `registry/component_mandatoriness.yaml` | Modify the 10 entries and the header comment: drop `failure_category` and the MCP-003 question, keep the MCP-004 question. | The field is removed and MCP-003 closes. | REQ-001, REQ-004 / AC-1, AC-3 | `registry/component_mandatoriness.yaml` header names MCP-003 and each entry holds the field (checked in Step 3) | `tests/shared/test_component_mandatoriness.py` | Verified |
| `scripts/shared/component_mandatoriness.py` | Modify `_ENTRY_FIELDS`, `ComponentClassification`, and `_normalize_entry` to drop the field. | The loader requires the field today. | REQ-001 / AC-1 | `scripts/shared/component_mandatoriness.py`: `failure_category` in `_ENTRY_FIELDS`, the dataclass, and `_normalize_entry` (checked in Step 3) | `tests/shared/test_component_mandatoriness.py` | Verified |
| `tools/generate_reference_table.py` | Modify `_component_mandatoriness_entries` to stop emitting the field. | The builder copies the field into the manifest. | REQ-001 / AC-1 | `tools/generate_reference_table.py`: `"failure_category": entry_raw.get("failure_category")` (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `schemas/contract_manifest.json` | Modify the `component_mandatoriness` entry schema to drop the property. | The schema declares the property. | REQ-001 / AC-1 | `schemas/contract_manifest.json`: `"failure_category"` under the `component_mandatoriness` branch, not in `required` (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `tools/check_module_size_tools_baseline.txt` | Modify the `generate_reference_table.py` ceiling to the new file size. | The file is baselined above the size gate and shrinks. | REQ-001 / AC-4 | `tools/check_module_size_tools_baseline.txt`: `generate_reference_table.py	53651` (checked in Step 3) | N/A: checker baseline | Verified |
| `registry/manifests/component_mandatoriness.yaml` | Modify by regeneration only. | The generated manifest carries the field in 10 entries. | REQ-001 / AC-1 | `registry/manifests/component_mandatoriness.yaml`: `failure_category: safety-integrity` lines (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `tests/shared/test_component_mandatoriness.py` | Modify `_NONEMPTY_FIELDS`, `_valid_entry`, the frozen-map test, and add an unknown-field case to `test_malformed_single_entry_rejected`. | Fixtures name the field and no case covers an unknown field. | REQ-001, REQ-002 / AC-2 | `tests/shared/test_component_mandatoriness.py`: cases are `missing-field`, `empty-classification`, `unknown-classification` only (checked in Step 3) | itself | Verified |
| `tests/tools/test_generate_reference_table.py` | Modify the fixture registry entries `alpha` and `beta`. | The fixtures carry the field. | REQ-001 / AC-1 | `tests/tools/test_generate_reference_table.py`: two `failure_category` fixture lines (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_validation.py` | Modify `_write_registry` to drop the field. | The loader would reject the fixture. | REQ-001, REQ-003 / AC-2 | `tests/agent/test_startup_validation.py`: `_write_registry` sets `failure_category` (checked in Step 3) | itself | Verified |
| `tests/agent/test_production_config_validator.py` | Modify `_mandatoriness_entry` to drop the argument. | The dataclass would reject the argument. | REQ-001, REQ-003 / AC-2 | `tests/agent/test_production_config_validator.py`: `_mandatoriness_entry` passes `failure_category` (checked in Step 3) | itself | Verified |
| `scripts/agent/startup_validation.py` | Modify the `_rag_unverified_status` docstring to drop the mention. | The docstring names a removed field. | REQ-001 / AC-1 | `scripts/agent/startup_validation.py`: docstring text `it names behavior only, not `failure_category`` (checked in Step 3) | `tests/agent/test_startup_validation.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: delete the MCP-003 entry and the `MCP-003` value in the MCP-004 `Related` field. | A resolved item is not kept in the inventory. | REQ-004 / AC-3 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: `#### MCP-003` and MCP-004 `Related` (checked in Step 3) | N/A: documentation checker | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/production_config_validator.py` | Consumes `ComponentClassification`; must not read the removed attribute | REQ-003 |
| `tools/_contract_manifests.py` | Validates the manifest against the schema before writing | REQ-001 |
| `tests/tools/test_check_contract_drift.py` | Exercises the manifest schema | REQ-001 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Items 4, 7, 8, and 13 bound the change | REQ-003 |
| `deploy/deploy.sh` | Syncs `registry/` with `rsync --delete` | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "failure_category" registry schemas tools docs scripts` finds nothing, and `tests/` keeps only `test_rag_check_failure_category` and the unknown-field case.
- `AC-2` (`REQ-002`, `REQ-003`): the four target test modules pass, including a case where an entry with an extra field is rejected.
- `AC-3` (`REQ-004`): `rg -n "MCP-003" docs registry config` finds nothing and the inventory conformance check passes.
- `AC-4` (`REQ-001`): the manifest drift check and the validation gates pass.

## Tests
- `REQ-002`: add an `unknown-field` case that expects the loader's `has unknown field(s)` error. Use a neutral field name.
- `REQ-001`, `REQ-003`: update fixtures and run the four target test modules.

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md` only: the MCP-003 entry is removed (`REQ-004`). The `agent_08_04` table does not render the field.

## Assumptions
- The diff only removes lines under `scripts/`, so changed-line coverage is not expected to fall below the threshold.
- Overlaps with the Frozen Plans ctxasm001, cmdrm001, and sqlres001 (inventory) are compatible: they change AGENT-014 or append a Part 2 entry, not MCP entries.
- The overlap with the Frozen Plan taudit001 (generator tests) is compatible: it adds a decorator to another test.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `registry/component_mandatoriness.yaml` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/component_mandatoriness.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/generate_reference_table.py` | Modify | Low | 4 | High (100% single author) | not applicable (not rsynced) |
| `schemas/contract_manifest.json` | Modify | Medium | 0 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_module_size_tools_baseline.txt` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `registry/manifests/component_mandatoriness.yaml` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_component_mandatoriness.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_generate_reference_table.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_validation.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_production_config_validator.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_validation.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | 71 | High (100% single author) | not applicable (rsynced) |

## Design
- Consumer scan (`failure_category`): the loader, builder, schema, fixtures, docstring, and inventory are target rows. ADR test citations are not affected: no cited test is renamed.
- Consumer scan (`component_mandatoriness`): `production_config_validator.py` and `startup_validation.py` do not read the attribute; MCP and agent docs that name the registry are not affected: they do not name the field.
- Architecture: `shared.component_mandatoriness` keeps its imports and public functions; no layer contract changes. No persisted database schema changes.
- Module size: `tools/generate_reference_table.py` shrinks below its recorded ceiling, so `tools/check_module_size_tools_baseline.txt` is a target row. Pinned counts, tool inventory, and skill size: not affected.
- No replacement field and no compatibility shim: the registry and the loader ship together.

## Implementation steps
1. **Phase 1: Remove the field**
   - [ ] Remove the field from `registry/component_mandatoriness.yaml`, `scripts/shared/component_mandatoriness.py`, `tools/generate_reference_table.py`, and `schemas/contract_manifest.json` (REQ-001).
   - [ ] Update the ceiling in `tools/check_module_size_tools_baseline.txt`, then run the generator to rewrite `registry/manifests/component_mandatoriness.yaml` (REQ-001).
   - [ ] Update `tests/shared/test_component_mandatoriness.py`, `tests/tools/test_generate_reference_table.py`, `tests/agent/test_startup_validation.py`, and `tests/agent/test_production_config_validator.py`, and add the unknown-field case (REQ-001, REQ-002, REQ-003).
2. **Phase 2: Remove the remaining mentions**
   - [ ] Remove the docstring mention in `scripts/agent/startup_validation.py` (REQ-001).
   - [ ] Delete the MCP-003 entry and reference in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (REQ-004).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the Validation plan commands (REQ-001, REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; code and `registry/` deploy together, and deploying is the user's decision (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Loader, builder, startup validation | Unit | `uv run pytest tests/shared/test_component_mandatoriness.py tests/tools/test_generate_reference_table.py tests/agent/test_startup_validation.py tests/agent/test_production_config_validator.py -q` | All pass | 161 passed |
| Manifest | Drift check | `uv run python tools/generate_reference_table.py --check` | No drift | No drift found |
| Inventory | Conformance | `uv run python tools/check_issue_inventory_conformance.py` | Pass | Pass |
| All targets | Gates | `uv run python tools/run_validation_gates.py --full` | No new failure against `tools/known_test_failures_baseline.txt` | Not run on host: the working tree holds another task's uncommitted changes; hand off to the implementer |
| Changed `scripts/` lines | Coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | 90% or more | Not run on host: same reason; hand off to the implementer |

## Risks
- **Risk**: deploying code without the new registry, or the reverse, makes the loader reject every entry and Agent startup aborts → **Mitigation**: deploy `scripts/` and `registry/` in one `deploy.sh` run.
- **Risk**: the loader, schema, and manifest disagree in an intermediate commit → **Mitigation**: Phase 1 lands as one commit.
- **Risk**: another task's uncommitted files get staged with this change → **Mitigation**: stage only the target rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the field | Completed | — | 20261225-124609 |  |
| 2 | Remove the remaining mentions | Completed | — | 20261225-124609 |  |
| 3 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-121850_01_registry_component_mandatoriness.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_02_scripts_shared_component_mandatoriness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_03_tools_generate_reference_table.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_04_schemas_contract_manifest.json.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_05_tools_check_module_size_tools_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_06_registry_manifests_component_mandatoriness.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_07_tests_shared_test_component_mandatoriness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_08_tests_tools_test_generate_reference_table.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_10_tests_agent_test_production_config_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-121850_11_scripts_agent_startup_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-121850_12_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-104155_mcp003_failure-category-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-104915
- **Evidence revision**: fbc6c071a8bb2762fc56e36a96c21f3d23f65b45
- **Related target files**: `registry/component_mandatoriness.yaml`, `scripts/shared/component_mandatoriness.py`, `tools/generate_reference_table.py`, `tools/check_module_size_tools_baseline.txt`, `schemas/contract_manifest.json`, `registry/manifests/component_mandatoriness.yaml`, `tests/shared/test_component_mandatoriness.py`, `tests/tools/test_generate_reference_table.py`, `tests/agent/test_startup_validation.py`, `tests/agent/test_production_config_validator.py`, `scripts/agent/startup_validation.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `registry/component_mandatoriness.yaml` | 1 | AC-1, AC-3 | `tests/shared/test_component_mandatoriness.py` | Explicit in issue |
| REQ-004 | Required Changes | `registry/component_mandatoriness.yaml` | 1 | AC-1, AC-3 | `tests/shared/test_component_mandatoriness.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/shared/component_mandatoriness.py` | 1 | AC-1 | `tests/shared/test_component_mandatoriness.py` | Explicit in issue |
| REQ-001 | Required Changes | `tools/generate_reference_table.py` | 1 | AC-1 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-001 | Required Changes | `schemas/contract_manifest.json` | 1 | AC-1 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-001 | Required Changes | `tools/check_module_size_tools_baseline.txt` | 1 | AC-4 | Validation gates and manifest drift check | Explicit in issue |
| REQ-001 | Required Changes | `registry/manifests/component_mandatoriness.yaml` | 1 | AC-1 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/shared/test_component_mandatoriness.py` | 1 | AC-2 | `tests/shared/test_component_mandatoriness.py` | Explicit in issue |
| REQ-002 | Testing Expectations | `tests/shared/test_component_mandatoriness.py` | 1 | AC-2 | `tests/shared/test_component_mandatoriness.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/tools/test_generate_reference_table.py` | 1 | AC-1 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_startup_validation.py` | 1 | AC-2 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `tests/agent/test_startup_validation.py` | 1 | AC-2 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_production_config_validator.py` | 1 | AC-2 | `tests/agent/test_production_config_validator.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `tests/agent/test_production_config_validator.py` | 1 | AC-2 | `tests/agent/test_production_config_validator.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/startup_validation.py` | 2 | AC-1 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-004 | Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 2 | AC-3 | Inventory conformance check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-121850 -->
