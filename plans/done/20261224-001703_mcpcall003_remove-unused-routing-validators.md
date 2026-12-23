## Goal
- Only the production-used routing validator remains.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after agentboot002, which removes the last production caller of check_tool_safety_tiers and edits mcp_03_02.

## Background
- `verify_routing_against_live`, `verify_tool_safety_tiers`, `verify_unknown_tool_safety_tiers`, the outcome types, `check_unknown_tool_safety_tiers`, and the registry `get_servers` and `validate_tool_names_match` have no production caller.
- `check_tool_safety_tiers` loses its only production caller (`check_routing_safety_tiers`) with agentboot002, so it is removed too; the producer-declaration coverage in `tests/shared/test_tool_safety_tiers.py` (cited by ADR-003) is kept as a direct comparison in that test.

## Problem
Unused surface around a safety mechanism invites wrong assumptions about what is checked.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the typed wrappers, outcome types, both safety-tier checks, and the two unused registry methods; keep validate_routing_against_live and keep producer-declaration coverage in the test.

## Requirements
- `REQ-001`: The routing validation module exposes only validate_routing_against_live, and ToolRegistry has no get_servers or validate_tool_names_match.
- `REQ-002`: The real producer declarations are still tested to match the seed registry in both directions.
- `REQ-003`: Docstrings and documents name only existing functions.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_routing_validation.py` | Modify: delete check_tool_safety_tiers, check_unknown_tool_safety_tiers, the three verify functions, RoutingCheckStatus, RoutingCheckOutcome, the check and reason constants, and the unused imports. | None has a production caller after agentboot002. | REQ-001; AC-1 | rg -e 'verify_' -e 'check_tool_safety_tiers' -e 'check_unknown' scripts (checked in Step 2) | `tests/shared/test_tool_routing_validation.py`, `tests/shared/test_tool_safety_tiers.py` | Verified |
| `scripts/shared/tool_registry.py` | Modify: delete get_servers and validate_tool_names_match and correct the module docstring's drift list. | Neither method has any caller. | REQ-001, REQ-003; AC-1, AC-3 | rg -e 'get_servers' -e 'validate_tool_names_match' scripts tests (checked in Step 2) | `tests/shared/test_tool_registry.py` | Verified |
| `scripts/shared/tool_metadata.py` | Modify: drop the docstring sentence that places a verification outcome in the routing validation module. | The outcome type is removed. | REQ-003; AC-3 | module docstring Boundary paragraph (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_tool_routing_validation.py` | Modify: delete the verify and outcome-construction test classes and their imports, keeping the routing authority tests. | They test removed members. | REQ-001; AC-1 | TestVerify* and TestRoutingCheckOutcomeConstruction (checked in Step 2) | `tests/shared/test_tool_routing_validation.py` | Verified |
| `tests/shared/test_tool_safety_tiers.py` | Modify: compare the producer registry names with get_registry().get_all_tool_names() directly in both directions, delete the early-return tests, and fix the docstring. | The helper functions are removed but the producer coverage is cited by ADR-003. | REQ-001, REQ-002; AC-1, AC-2 | TestRealProducerSafetyTiers (checked in Step 2) | `tests/shared/test_tool_safety_tiers.py` | Verified |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify: replace the Safety Tier Verification bullets with a statement that discovery validation enforces declared tiers and the test compares them with the seed. | It names removed functions. | REQ-003; AC-3 | Safety Tier Verification section (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify: replace the sentence about the two safety-tier checks with the coverage test. | It names removed functions. | REQ-003; AC-3 | check_tool_safety_tiers mention (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify: delete the sentence about the typed verify entry points. | They are removed. | REQ-003; AC-3 | ToolDefinition Boundary Conditions (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify: delete the sentence about the two safety-tier checks. | They are removed. | REQ-003; AC-3 | Validation functions section (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | INV-04 requires only config and live drift validation and cites the tier test. | REQ-002 |
| `scripts/agent/services/mcp_tool_discovery.py` | The remaining production caller. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e 'verify_routing' -e 'verify_tool_safety' -e 'verify_unknown' -e 'safety_tiers\(' -e 'RoutingCheck' -e 'get_servers\b' -e 'validate_tool_names_match' scripts tests docs finds nothing apart from test file names.
- `AC-2` (`REQ-002`): test_tool_safety_tiers.py fails when a seed tool has no producer declaration or a declared tool is not seeded.
- `AC-3` (`REQ-003`): The listed documents and docstrings name no removed member.

## Tests
- tests/shared/test_tool_routing_validation.py
- tests/shared/test_tool_safety_tiers.py
- tests/shared/test_tool_registry.py
- tests/mcp_servers/cicd/test_tool_server_layer_consistency.py

## Documentation Impact
mcp_03_02, mcp_05_03, shared_02_02, shared_03_02.

## Assumptions
- No ADR requires a removed function.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_routing_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/tool_registry.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/tool_metadata.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_routing_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_safety_tiers.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Deletion only; the tier comparison becomes two set assertions in the test.

## Implementation steps
1. **Phase 1: Delete members**
   - [ ] Remove the unused code. (REQ-001, REQ-003; `scripts/shared/tool_routing_validation.py`, `scripts/shared/tool_registry.py`, `scripts/shared/tool_metadata.py`)
2. **Phase 2: Update tests**
   - [ ] Trim and rewrite tests. (REQ-001, REQ-002; `tests/shared/test_tool_routing_validation.py`, `tests/shared/test_tool_safety_tiers.py`)
3. **Phase 3: Update documents**
   - [ ] Correct the four documents. (REQ-003; `docs/22_mcp/mcp_03_02_tool-registry.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/shared/test_tool_routing_validation.py tests/shared/test_tool_safety_tiers.py tests/shared/test_tool_registry.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Producer coverage is lost with the helpers. → **Mitigation**: The test performs the same comparison directly.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete members | Completed | — | 20261224-013634 |  |
| 2 | Update tests | Completed | — | 20261224-013634 |  |
| 3 | Update documents | Completed | — | 20261224-013634 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003650_01_scripts_shared_tool_routing_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003650_02_scripts_shared_tool_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003650_03_scripts_shared_tool_metadata.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003650_06_docs_22_mcp_mcp_03_02_tool-registry.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003650_07_docs_22_mcp_mcp_05_03_fail-open-fail-closed-and-risk-tiers.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003650_08_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003650_09_docs_40_shared_shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234826_mcpcall003_remove-unused-routing-validators.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001703
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/shared/tool_routing_validation.py`, `scripts/shared/tool_registry.py`, `scripts/shared/tool_metadata.py`, `tests/shared/test_tool_routing_validation.py`, `tests/shared/test_tool_safety_tiers.py`, `docs/22_mcp/mcp_03_02_tool-registry.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/tool_routing_validation.py` | 1 | AC-1 | `tests/shared/test_tool_routing_validation.py`, `tests/shared/test_tool_safety_tiers.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/tool_registry.py` | 1 | AC-1, AC-3 | `tests/shared/test_tool_registry.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/shared/tool_registry.py` | 1 | AC-1, AC-3 | `tests/shared/test_tool_registry.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/shared/tool_metadata.py` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_routing_validation.py` | 2 | AC-1 | `tests/shared/test_tool_routing_validation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_safety_tiers.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_safety_tiers.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_tool_safety_tiers.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_safety_tiers.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003650 -->
