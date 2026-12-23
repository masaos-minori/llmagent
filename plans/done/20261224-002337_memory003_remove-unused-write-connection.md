## Goal
- The three memory write operations open their own connection and take no caller-supplied handle.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- `save_event`, `write_relation`, and `increment_recurrence` in `write_ops.py` take `db=`; production calls in `ingestion.py` never pass it; one test does.

## Problem
Unused branches in the write path.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the `db` parameter and its branches so there is one write path.

## Requirements
- `REQ-001`: `save_event`, `write_relation`, and `increment_recurrence` have no `db` parameter, and the default path's transaction and critical-capacity refusal are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Modify: remove the `db` parameter and branches from the three write functions. | Production never passes it. | REQ-001; AC-1 | ingestion.py calls pass db_config only (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify: delete `test_refusal_applies_to_the_caller_supplied_connection`. | It only exercises the removed parameter. | REQ-001; AC-1 | db=connection is the only db= use in tests (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `registry/manifests/memory_api.yaml` | Modify: regenerate the three write signatures. | Signatures change. | REQ-001; AC-1 | save_event signature entry lists db (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify: regenerate the reference table. | Signatures change. | REQ-001; AC-1 | rows save_event, write_relation, increment_recurrence list db (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | The only production caller | REQ-001 |
| `tests/agent/test_capacity_monitor.py` | Covers the refusal on the default path | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): None of the three signatures carries `db`, and the existing refusal and write tests pass.

## Tests
- `tests/agent/memory/test_memory_layer.py`
- `tests/agent/memory/test_memory_vec_session.py`
- `tests/agent/test_capacity_monitor.py`
- `tests/agent/test_session_memory_boundary.py`

## Documentation Impact
Generated memory reference and manifest.

## Assumptions
- No external tool calls these functions with `db=`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | N/A | N/A | rsynced |
| `registry/manifests/memory_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Each function keeps only its current `SQLiteHelper(...).open(write_mode=True)` plus `begin_immediate()` branch.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_layer.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_vec_session.py tests/agent/test_capacity_monitor.py tests/agent/test_session_memory_boundary.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |
| docs, tools, manifests | Gate | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The guard against bypassing the capacity check loses its test → **Mitigation**: The bypass no longer exists; the refusal tests for the default path remain

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015351 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003909_01_scripts_agent_memory_write_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003909_03_registry_manifests_memory_api.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003909_04_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235108_memory003_remove-unused-write-connection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002337
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_layer.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/write_ops.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `registry/manifests/memory_api.yaml` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003909 -->
