## Goal
- Every float configuration key accepts an integer literal and still rejects a bool.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: issue ebauthz001 is implemented first (same file `scripts/eventbus/config.py`).

## Background
- `shared/config_field_types.strict_float` widens an int.
- `scripts/audit_store/writer_config.py` accepts an int.
- `scripts/eventbus/config.py` and `shared/config_utils` reject an int for a float key.
- `scripts/db/config.py` reads its path keys with plain `cfg.get`, outside the shared field-type errors.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed for the EventBus loop and both `config_utils` accessors; `strict_float` and `writer_config` already accept an int.
- The db path part is a separate type-checking gap, not a float rule; it is kept as its own requirement.

## Problem
`sse_heartbeat_interval = 30` stops the EventBus, while the same form is valid elsewhere.

## Reason for Change
The operator cannot predict which form a file accepts.

## Implementation Intent
Widen int to float in the shared accessors and in the EventBus type loop.

## Requirements
- `REQ-001`: An integer literal is accepted and returned as float for every float key in the EventBus and shared accessors.
- `REQ-002`: A bool is still rejected.
- `REQ-003`: A non-string database path raises `ValueError` naming the key.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_utils.py` | Modify: widen int for float in both accessors. | `isinstance(30, float)` is false. | REQ-001, REQ-002; AC-1, AC-2 | `get_typed`, `get_non_negative_number` (checked in Step 2) | `tests/shared/test_config_utils.py` | Verified |
| `scripts/eventbus/config.py` | Modify: widen int for float keys in the type loop. | The loop rejects `30`. | REQ-001, REQ-002; AC-1, AC-2 | `_CONFIG_KEY_TYPES` loop (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `scripts/db/config.py` | Modify: read the two path keys with `get_typed`. | Plain `cfg.get` accepts any type. | REQ-003; AC-3 | `rag_db_path=cfg.get(...)` (checked in Step 2) | `tests/db/test_db_config.py` | Verified |
| `tests/shared/test_config_utils.py` | Modify: add int-for-float cases. | New behavior. | REQ-001, REQ-002; AC-1, AC-2 | type matrix tests (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_eventbus_config.py` | Modify: add int-for-float cases. | New behavior. | REQ-001, REQ-002; AC-1, AC-2 | `_STRICT_FLOAT_KEYS` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/db/test_db_config.py` | Modify: add the path type case. | New behavior. | REQ-003; AC-3 | existing db config tests (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Accessor and loader tests cover int input for each float key.
- `AC-2` (`REQ-002`): Existing bool-rejection tests pass.
- `AC-3` (`REQ-003`): A db config test covers a non-string path.

## Tests
- int, float, and bool input per accessor; loader cases.

## Documentation Impact
None: no document states that an integer is rejected.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_utils.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_config_utils.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_db_config.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`get_typed(..., float, ...)` and `get_non_negative_number(..., float, ...)` accept a non-bool int and return `float(value)`. The EventBus type loop converts an int for a float key before `isinstance`. `db/config.py` reads `rag_db_path` and `session_db_path` with `get_typed(str)`, so a wrong type raises `ValueError`; absent keys still give an empty string.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003; `scripts/shared/config_utils.py`, `scripts/eventbus/config.py`, `scripts/db/config.py`, `tests/shared/test_config_utils.py`, `tests/eventbus/test_eventbus_config.py`, `tests/db/test_db_config.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/shared/test_config_utils.py tests/eventbus/test_eventbus_config.py tests/db/test_db_config.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A test pins int rejection for a float key → **Mitigation**: Run the full suite; `strict_int` behavior is untouched.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130135 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121426_01_scripts_shared_config_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121426_02_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121426_03_scripts_db_config.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115029_cfgfloat001_unify-config-float-rules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120218
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/shared/config_utils.py`, `scripts/eventbus/config.py`, `scripts/db/config.py`, `tests/shared/test_config_utils.py`, `tests/eventbus/test_eventbus_config.py`, `tests/db/test_db_config.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/config_utils.py` | 1 | AC-1, AC-2 | `tests/shared/test_config_utils.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/config_utils.py` | 1 | AC-1, AC-2 | `tests/shared/test_config_utils.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1, AC-2 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1, AC-2 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/db/config.py` | 1 | AC-3 | `tests/db/test_db_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_config_utils.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_config_utils.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_config.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_config.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/db/test_db_config.py` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121426 -->
