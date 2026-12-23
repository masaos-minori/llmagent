## Goal
- The unused transport error formatter and its type are gone.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after mcpcall003, which also edits shared_02_02.

## Background
- In `scripts/` only the definitions exist; the tests are in `tests/shared/test_tool_executor_helpers.py` and `tests/agent/test_llm_client.py`. The registry manifests and generated references do not list them.

## Problem
Unused types and formatting.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete both definitions, their tests, and their document mentions.

## Requirements
- `REQ-001`: format_transport_error and TransportErrorInfo are removed and tool_hash_key is unchanged.
- `REQ-002`: Documents no longer mention the type.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_executor_helpers.py` | Modify: delete format_transport_error and the TransportErrorInfo import. | Only tests call it. | REQ-001; AC-1 | rg format_transport_error scripts (checked in Step 2) | `tests/shared/test_tool_executor_helpers.py` | Verified |
| `scripts/shared/transport_dto.py` | Modify: delete TransportErrorInfo. | Only the removed function builds it. | REQ-001; AC-1 | rg TransportErrorInfo scripts (checked in Step 2) | `tests/shared/test_tool_executor_helpers.py` | Verified |
| `tests/shared/test_tool_executor_helpers.py` | Modify: delete the two formatter tests and the import. | They test the removed function. | REQ-001; AC-1 | test_format_transport_error_* (checked in Step 2) | `tests/shared/test_tool_executor_helpers.py` | Verified |
| `tests/agent/test_llm_client.py` | Modify: delete TestFormatTransportError and the TransportErrorInfo import. | They test the removed function. | REQ-001; AC-1 | class TestFormatTransportError (checked in Step 2) | `tests/agent/test_llm_client.py` | Verified |
| `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | Modify: remove TransportErrorInfo from the type list. | The type is removed. | REQ-002; AC-2 | Agent action and tool metadata bullet (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify: remove TransportErrorInfo from the section heading and delete its sentence. | The type is removed. | REQ-002; AC-2 | section 6a (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_executor.py` | Check for re-exports before deletion. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e 'format_transport_error' -e 'TransportErrorInfo' scripts tests finds nothing and the helper tests pass.
- `AC-2` (`REQ-002`): rg -n TransportErrorInfo docs finds nothing.

## Tests
- tests/shared/test_tool_executor_helpers.py
- tests/agent/test_llm_client.py

## Documentation Impact
shared_02_01 and shared_02_02.

## Assumptions
- The manifests and generated references do not list either symbol.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_executor_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/transport_dto.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_executor_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_llm_client.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Deletion only.

## Implementation steps
1. **Phase 1: Delete**
   - [ ] Remove code and tests. (REQ-001; `scripts/shared/tool_executor_helpers.py`, `scripts/shared/transport_dto.py`, `tests/shared/test_tool_executor_helpers.py`, `tests/agent/test_llm_client.py`)
2. **Phase 2: Document**
   - [ ] Remove the mentions. (REQ-002; `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/shared/test_tool_executor_helpers.py tests/agent/test_llm_client.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An anchor link targets the renamed heading. → **Mitigation**: Search docs for the old anchor before renaming.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete | Completed | — | 20261224-013811 |  |
| 2 | Document | Completed | — | 20261224-013811 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003718_01_scripts_shared_tool_executor_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003718_02_scripts_shared_transport_dto.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003718_03_tests_shared_test_tool_executor_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003718_04_tests_agent_test_llm_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003718_05_docs_40_shared_shared_02_01_types_and_protocols-core-types.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003718_06_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234828_mcpcall005_remove-transport-error-format.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001716
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/shared/tool_executor_helpers.py`, `scripts/shared/transport_dto.py`, `tests/shared/test_tool_executor_helpers.py`, `tests/agent/test_llm_client.py`, `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/tool_executor_helpers.py` | 1 | AC-1 | `tests/shared/test_tool_executor_helpers.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/transport_dto.py` | 1 | AC-1 | `tests/shared/test_tool_executor_helpers.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_executor_helpers.py` | 1 | AC-1 | `tests/shared/test_tool_executor_helpers.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_client.py` | 1 | AC-1 | `tests/agent/test_llm_client.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003718 -->
