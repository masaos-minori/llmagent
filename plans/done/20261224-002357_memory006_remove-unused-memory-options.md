## Goal
- Unused extraction parameter and embedding status fields are removed.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: Implement after memory004, which also edits `extract.py`.

## Background
- `extract_memories(tool_call_id=)` is passed only by a test.
- Production reads only `enabled` and `circuit_open` of `EmbeddingClientStatus`; `fail_count`, `resets_in_sec`, and `local_only` are test-only.

## Problem
Unused surface.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Drop `tool_call_id` from the extraction call chain and `fail_count`, `resets_in_sec`, and `local_only` from the status snapshot; keep the event field, the schema column, and the local-only configuration check.

## Requirements
- `REQ-001`: `extract_memories` and its private helpers take no `tool_call_id`.
- `REQ-002`: `EmbeddingClientStatus` holds only `enabled` and `circuit_open`, and the local-only URL rejection is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/extract.py` | Modify: remove the `tool_call_id` parameter from `extract_memories`, `_try_extract_from_message`, and `_make_event`. | Production never passes it. | REQ-001; AC-1 | services.py calls extract_memories without it (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/embedding_client.py` | Modify: remove the three status fields and the `resets_in_sec` computation in `get_status`. | Production reads only `enabled` and `circuit_open`. | REQ-002; AC-2 | services.py get_activation_mode and get_counters (checked in Step 2) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify: delete `test_passes_tool_call_provenance`. | It only exercises the removed parameter. | REQ-001; AC-1 | tool_call_id='call-7' (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify: construct `EmbeddingClientStatus` with the two remaining fields. | Removed fields. | REQ-002; AC-2 | TestMemoryCounters._services (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_embedding_client.py` | Modify: replace status `local_only` assertions with `_config.local_only` and delete the status-reflection test. | Removed field. | REQ-002; AC-2 | status.local_only assertions (checked in Step 2) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `tests/agent/test_memory_local_only.py` | Modify: assert `client._config.local_only` instead of the status field. | Removed field. | REQ-002; AC-2 | get_status().local_only (checked in Step 2) | `tests/agent/test_memory_local_only.py` | Verified |
| `registry/manifests/memory_api.yaml` | Modify: regenerate the `extract_memories` signature. | Signature changes. | REQ-001; AC-1 | extract_memories signature entry (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify: regenerate the reference table. | Signature changes. | REQ-001; AC-1 | extract_memories row lists tool_call_id (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/services.py` | Only production reader of the status | REQ-002 |
| `scripts/agent/memory/models.py` | Event field kept | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The `extract_memories` signature has no `tool_call_id` and extraction tests pass.
- `AC-2` (`REQ-002`): Status has two fields, and a non-local URL with `local_only=True` still raises `ValueError`.

## Tests
- `tests/agent/memory/test_memory_extract.py`
- `tests/agent/memory/test_embedding_client.py`
- `tests/agent/memory/test_memory_layer.py`
- `tests/agent/test_memory_local_only.py`
- `tests/agent/test_agent_factory.py`

## Documentation Impact
Generated memory reference and manifest.

## Assumptions
- The `tool_call_id` column stays because removing it is a schema change outside this issue.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/extract.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/memory/embedding_client.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_embedding_client.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_memory_local_only.py` | Modify | Low | N/A | N/A | rsynced |
| `registry/manifests/memory_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`EpisodicEvent.tool_call_id` keeps its default `None`, so extraction simply stops passing it.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002; `scripts/agent/memory/extract.py`, `scripts/agent/memory/embedding_client.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/test_memory_local_only.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/memory/test_memory_extract.py tests/agent/memory/test_memory_layer.py tests/agent/memory/test_embedding_client.py tests/agent/test_memory_local_only.py tests/agent/test_agent_factory.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |
| docs, tools, manifests | Gate | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A diagnostic wanted the failure count → **Mitigation**: The client still logs it when the circuit opens

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015437 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003950_01_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003950_02_scripts_agent_memory_embedding_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003950_04_tests_agent_memory_test_memory_layer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003950_06_tests_agent_test_memory_local_only.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003950_07_registry_manifests_memory_api.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003950_08_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235111_memory006_remove-unused-memory-options.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002357
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/embedding_client.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/test_memory_local_only.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/extract.py` | 1 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/memory/embedding_client.py` | 1 | AC-2 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_extract.py` | 1 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/memory/test_memory_layer.py` | 1 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/memory/test_embedding_client.py` | 1 | AC-2 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_memory_local_only.py` | 1 | AC-2 | `tests/agent/test_memory_local_only.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `registry/manifests/memory_api.yaml` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003950 -->
