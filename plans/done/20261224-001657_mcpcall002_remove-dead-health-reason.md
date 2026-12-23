## Goal
- The unused health reason extractor is gone and the document describes the displayed reason.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after agentboot001 and agentboot003, which edit health_models.py, the manifest, and agent_14; before mcpcall004, which edits the same document.

## Background
- `rg` finds only its definition, its own tests, one document, and a manifest; the displayed reason comes from `_display_reason` in `services/mcp_status.py`.

## Problem
The document describes behavior that does not run.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete extract_health_reason and document _display_reason; keep the summarizers used by interpret_health_body.

## Requirements
- `REQ-001`: extract_health_reason and its tests are removed and interpretation behavior is unchanged.
- `REQ-002`: The display-reason section and verification list describe _display_reason, and the manifest and reference match.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify: delete extract_health_reason. | It has no production caller. | REQ-001; AC-1 | rg extract_health_reason scripts (checked in Step 2) | `tests/agent/shared/test_mcp_health_interpretation.py` | Verified |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Modify: delete TestExtractHealthReason and its import. | It tests only the removed function. | REQ-001; AC-1 | class TestExtractHealthReason (checked in Step 2) | `tests/agent/shared/test_mcp_health_interpretation.py` | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify: replace the priority table and its consumer notes with the _display_reason rule (first readiness reason code, empty when the body is refused or has no code) and remove the priority-table test citation. | It describes code that does not run. | REQ-002; AC-2 | services/mcp_status.py _display_reason (checked in Step 2) | N/A: no test covers it | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest without extract_health_reason. | The function is removed. | REQ-002; AC-2 | name: extract_health_reason (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify: re-render the reference table from the manifest. | It lists the removed function. | REQ-002; AC-2 | extract_health_reason row (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_status.py` | The live display reason. | REQ-002 |
| `tests/agent/commands/test_cmd_mcp.py` | Coverage of the displayed reason. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n extract_health_reason scripts tests docs registry finds nothing and the interpretation tests pass.
- `AC-2` (`REQ-002`): The section names _display_reason and uv run python tools/generate_reference_table.py --check passes.

## Tests
- tests/agent/shared/test_mcp_health_interpretation.py
- tests/agent/commands/test_cmd_mcp.py

## Documentation Impact
mcp_06_10 and the regenerated agent_14.

## Assumptions
- cast, _dependency_entries, and both summarizers keep other users.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Low | N/A | N/A | not applicable |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Pure deletion plus a documentation correction.

## Implementation steps
1. **Phase 1: Delete**
   - [ ] Remove the function and tests. (REQ-001; `scripts/agent/shared/health_models.py`, `tests/agent/shared/test_mcp_health_interpretation.py`)
2. **Phase 2: Document**
   - [ ] Rewrite the section and regenerate. (REQ-002; `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/shared/test_mcp_health_interpretation.py tests/agent/commands/test_cmd_mcp.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A dependency-shape case is covered only by the removed tests. → **Mitigation**: TestInterpretHealthBody already covers dict and list dependency shapes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete | Completed | — | 20261224-013612 |  |
| 2 | Document | Completed | — | 20261224-013612 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003636_01_scripts_agent_shared_health_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003636_03_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003636_04_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003636_05_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234825_mcpcall002_remove-dead-health-reason.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001657
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/shared/health_models.py`, `tests/agent/shared/test_mcp_health_interpretation.py`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/shared/health_models.py` | 1 | AC-1 | `tests/agent/shared/test_mcp_health_interpretation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/shared/test_mcp_health_interpretation.py` | 1 | AC-1 | `tests/agent/shared/test_mcp_health_interpretation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `registry/manifests/agent_api.yaml` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003636 -->
