## Goal
- Three small LLM modules are merged into their consumers.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after shared003. Apply after the frozen plans that share files: mcpboot004 (check_docstrings_baseline.txt); mcpcall001 (test_rag_turn_integration.py); mcpcall003 (shared_02_02_types_and_protocols-tool-and-execution-dto.md); mcpcall005 (shared_02_01_types_and_protocols-core-types.md, shared_02_02_types_and_protocols-tool-and-execution-dto.md); repl001 (test_orchestrator.py, test_orchestrator_integration.py); repl002 (test_orchestrator.py, test_orchestrator_integration.py); repl004 (test_llm_turn_runner.py, test_orchestrator.py, test_rag_turn_integration.py); session002 (test_llm_turn_runner.py, test_orchestrator.py).

## Background
- `llm_types.py` already imports `types`; `llm_payload.py` is imported only by `llm_reconnect.py`; `llm_transport_errors.py` only by `llm_sse_stream.py`.

## Problem
Small modules beside their consumers.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Merge each into its single target under the owner's merge instruction.

## Requirements
- `REQ-001`: The three modules are deleted and their contents live in `types.py`, `llm_reconnect.py`, and `llm_sse_stream.py`.
- `REQ-002`: The shared documents cite the new locations.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/llm_types.py` | Delete: after moving `LLMUsage` and `LLMResponse`. | Small module. | REQ-001; AC-1 | `rg llm_types` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/types.py` | Modify: add the `LLMUsage` and `LLMResponse` dataclasses. | It already defines `LLMMessage`. | REQ-001; AC-1 | `from shared.types import LLMMessage` in `llm_types` (checked in Step 2) | `tests/shared/test_llm_reconnect.py` | Verified |
| `scripts/shared/llm_payload.py` | Delete: after moving `LlmPayloadHandler`. | Single importer. | REQ-001; AC-1 | `rg llm_payload` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/llm_reconnect.py` | Modify: add `LlmPayloadHandler` and take the DTOs from `shared.types`. | Only consumer. | REQ-001; AC-1 | `LlmPayloadHandler.parse_response` (checked in Step 2) | `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_payload.py` | Verified |
| `scripts/shared/llm_transport_errors.py` | Delete: after moving `LlmTransportErrorHandler`. | Single importer. | REQ-001; AC-1 | `rg llm_transport_errors` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/llm_sse_stream.py` | Modify: add `LlmTransportErrorHandler` and its status constant and take `LLMMessage` from `shared.types`. | Only consumer. | REQ-001; AC-1 | `translate_stream_error` (checked in Step 2) | `tests/shared/test_llm_transport_errors.py` | Verified |
| `scripts/shared/llm_client.py` | Modify: import `LLMResponse` from `shared.types`. | Import moved. | REQ-001; AC-1 | `from shared.llm_types import LLMResponse` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/llm_sse_helpers.py` | Modify: import `LLMUsage` from `shared.types`. | Import moved. | REQ-001; AC-1 | `from shared.llm_types import LLMUsage` (checked in Step 2) | N/A: no test covers it | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: delete the `shared/llm_types.py` line. | The file no longer exists. | REQ-001; AC-1 | baseline entry (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_llm_reconnect.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/shared/test_llm_reconnect.py` | Verified |
| `tests/shared/test_llm_stream_exit_contract.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/shared/test_llm_stream_exit_contract.py` | Verified |
| `tests/shared/test_llm_payload.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/shared/test_llm_payload.py` | Verified |
| `tests/shared/test_llm_transport_errors.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/shared/test_llm_transport_errors.py` | Verified |
| `tests/integration/test_orchestrator_integration.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/integration/test_orchestrator_integration.py` | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/integration/test_rag_turn_integration.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify: update the imports of the merged modules. | The old modules are gone. | REQ-001; AC-1 | `rg 'llm_types/llm_payload/llm_transport_errors' tests` (checked in Step 2) | `tests/agent/test_tool_loop_guard_wiring.py` | Verified |
| `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | Modify: cite the new module of the moved type or handler. | The cited file is deleted. | REQ-002; AC-2 | `rg 'llm_types/llm_payload' docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify: cite the new module of the moved type or handler. | The cited file is deleted. | REQ-002; AC-2 | `rg 'llm_types/llm_payload' docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | Modify: cite the new module of the moved type or handler. | The cited file is deleted. | REQ-002; AC-2 | `rg 'llm_types/llm_payload' docs` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Layer contracts | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'llm_types|llm_payload\b|llm_transport_errors' scripts` returns nothing, `lint-imports` passes, and each target is under 32768 bytes.
- `AC-2` (`REQ-002`): `rg 'llm_types\.py|llm_payload\.py' docs/40_shared` returns nothing.

## Tests
- Existing LLM tests with updated imports.

## Documentation Impact
Three shared documents.

## Assumptions
- Test files keep their names.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/llm_types.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/types.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_payload.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_reconnect.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_transport_errors.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_sse_stream.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_client.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/llm_sse_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `tools/check_docstrings_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `tests/shared/test_llm_reconnect.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_llm_stream_exit_contract.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_llm_payload.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_llm_transport_errors.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_orchestrator_integration.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`types.py` imports nothing from `shared`, so no cycle arises. Combined sizes are far below the limit (largest target about 10 KB). `llm_reconnect` already imports `llm_sse_helpers`.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/shared/llm_types.py`, `scripts/shared/types.py`, `scripts/shared/llm_payload.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_transport_errors.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_client.py`, `scripts/shared/llm_sse_helpers.py`, `tools/check_docstrings_baseline.txt`, `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_stream_exit_contract.py`, `tests/shared/test_llm_payload.py`, `tests/shared/test_llm_transport_errors.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_tool_loop_guard_wiring.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_orchestrator.py tests/agent/test_tool_loop_guard_wiring.py tests/integration/test_orchestrator_integration.py tests/integration/test_rag_turn_integration.py tests/shared/test_llm_payload.py tests/shared/test_llm_reconnect.py tests/shared/test_llm_stream_exit_contract.py tests/shared/test_llm_transport_errors.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A missed importer → **Mitigation**: Repository-wide `rg` plus the full suite.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-025103 |  |
| 2 | Documentation | Completed | — | 20261224-025103 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004734_01_scripts_shared_llm_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_02_scripts_shared_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_03_scripts_shared_llm_payload.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_04_scripts_shared_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_05_scripts_shared_llm_transport_errors.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_06_scripts_shared_llm_sse_stream.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_07_scripts_shared_llm_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_08_scripts_shared_llm_sse_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_09_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_10_tests_shared_test_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_11_tests_shared_test_llm_stream_exit_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_14_tests_integration_test_orchestrator_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_15_tests_integration_test_rag_turn_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_16_tests_agent_test_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_17_tests_agent_test_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_18_tests_agent_test_tool_loop_guard_wiring.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004734_19_docs_40_shared_shared_02_01_types_and_protocols-core-types.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004734_20_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004734_21_docs_40_shared_shared_03_04_runtime_and_execution-caching-and-reference.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000309_shared005_merge-llm-helper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003159
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/shared/llm_types.py`, `scripts/shared/types.py`, `scripts/shared/llm_payload.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_transport_errors.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_client.py`, `scripts/shared/llm_sse_helpers.py`, `tools/check_docstrings_baseline.txt`, `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_stream_exit_contract.py`, `tests/shared/test_llm_payload.py`, `tests/shared/test_llm_transport_errors.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/llm_types.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/types.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_payload.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_reconnect.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_payload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_transport_errors.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_sse_stream.py` | 1 | AC-1 | `tests/shared/test_llm_transport_errors.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_client.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/llm_sse_helpers.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_llm_reconnect.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_llm_stream_exit_contract.py` | 1 | AC-1 | `tests/shared/test_llm_stream_exit_contract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_llm_payload.py` | 1 | AC-1 | `tests/shared/test_llm_payload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_llm_transport_errors.py` | 1 | AC-1 | `tests/shared/test_llm_transport_errors.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_orchestrator_integration.py` | 1 | AC-1 | `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_rag_turn_integration.py` | 1 | AC-1 | `tests/integration/test_rag_turn_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator.py` | 1 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 1 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_loop_guard_wiring.py` | 1 | AC-1 | `tests/agent/test_tool_loop_guard_wiring.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004734 -->
