## Goal
- Production memory code reads `session_vector_enabled` directly.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: Implement after memory002 and memory003, which edit the same two files.

## Background
- `DbConfig` declares the field and `SQLiteHelper` has the property; `_vector_enabled` and `getattr` calls keep the pre-mode behavior for doubles.

## Problem
A compatibility fallback in production code.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Replace the `getattr` fallbacks with attribute access and delete the write-side helper.

## Requirements
- `REQ-001`: No `getattr` fallback for the session vector mode remains in `scripts/agent/memory/`, and behavior with a real config or helper is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify: read `self._db_config.session_vector_enabled` in `search` and `knn_search`. | The fallback only served doubles. | REQ-001; AC-1 | DbConfig.session_vector_enabled is a declared field (checked in Step 2) | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/write_ops.py` | Modify: delete `_vector_enabled` and read `db.session_vector_enabled` in `_insert_event`. | The fallback only served doubles. | REQ-001; AC-1 | SQLiteHelper.session_vector_enabled property (checked in Step 2) | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_layer.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/config.py` | Declares the field | REQ-001 |
| `scripts/db/helper.py` | Declares the property | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'getattr' scripts/agent/memory/retriever.py scripts/agent/memory/write_ops.py` shows no vector-mode use and the vector-mode tests pass.

## Tests
- `tests/agent/memory/test_memory_vec_session.py`
- `tests/agent/memory/test_memory_retriever.py`
- `tests/agent/memory/test_memory_layer.py`
- `tests/db/test_session_vector_mode.py`

## Documentation Impact
None.

## Assumptions
- Every production `db_config` is a `DbConfig`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/memory/write_ops.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Direct attribute access; no test double changes because the write doubles are `MagicMock` objects and configs are real `DbConfig` instances.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/agent/memory/retriever.py`, `scripts/agent/memory/write_ops.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/memory/test_memory_vec_session.py tests/agent/memory/test_memory_retriever.py tests/agent/memory/test_memory_layer.py tests/db/test_session_vector_mode.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A test double without the property reaches the write path → **Mitigation**: Run the full suite; add the attribute to that double

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015425 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003923_01_scripts_agent_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003923_02_scripts_agent_memory_write_ops.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235110_memory005_remove-vector-mode-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002344
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/write_ops.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1 | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/write_ops.py` | 1 | AC-1 | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003923 -->
