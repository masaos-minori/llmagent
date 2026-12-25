## Goal
- Generate tool-call logical ids with `uuid.uuid7()` only, removing the unreachable Python 3.13 fallback.

## Priority
Low

## Scope
- **In-Scope**: `_new_logical_call_id` body, docstring, unused imports, its fallback test.
- **Out-of-Scope**: `[tool.pyright] pythonVersion` unless pyright reports the call; the function name (three documents cite it).
- **Dependencies**: N/A: none

## Background
`pyproject.toml` sets `requires-python = ">=3.14"`, and every workflow under `.github/workflows/` uses Python 3.14.

## Problem
`Explicit in code`: `_new_logical_call_id` still reads `uuid7` through `getattr` and composes the UUID by hand. Its docstring and `test_fallback_id_is_valid_uuid7` state that CI runs 3.13, which is no longer true.

## Reason for Change
This is a compatibility leftover that cannot run on a supported interpreter.

## Implementation Intent
Keep `_new_logical_call_id` and replace its body with `return str(uuid.uuid7())`.

## Requirements
- `REQ-001`: Logical call ids stay UUIDv7 strings from `uuid.uuid7()`; a replay directive still supplies its original id.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify `_new_logical_call_id` to call `uuid.uuid7()` and drop `secrets` and `time`. | The fallback cannot run on Python 3.14. | `REQ-001`; AC-1 | `scripts/agent/tool_preparation.py` `_new_logical_call_id`; `pyproject.toml` requires Python 3.14 or later (checked in Step 3) | `tests/agent/test_tool_preparation.py` | Verified |
| `tests/agent/test_tool_preparation.py` | Delete `test_fallback_id_is_valid_uuid7`. | It tests the removed fallback. | `REQ-001`; AC-1 | `tests/agent/test_tool_preparation.py` asserts version 7 in `test_identical_args_get_distinct_logical_ids` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_tool_runner.py` | Replay id pins. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no `3.13` mention remains in the two target files and existing tests confirm ids are version 7.

## Tests
- (`REQ-001`) Existing `test_identical_args_get_distinct_logical_ids` asserts version 7; no new test needed.

## Documentation Impact
N/A: no document describes the fallback.

## Assumptions
- The function name stays because documents cite it (issue permits keeping it).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_tool_preparation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
N/A: no design choice.

## Implementation steps
1. **Phase 1: Simplify id generation**
   - [ ] Replace the fallback body with `uuid.uuid7()` (`REQ-001`; `scripts/agent/tool_preparation.py`)
2. **Phase 2: Update tests**
   - [ ] Delete the fallback test (`REQ-001`; `tests/agent/test_tool_preparation.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Unit | `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_runner.py -q` | Pass | `tests/agent` 5922 passed |

## Risks
- **Risk**: A supported interpreter lacks `uuid.uuid7`. → **Mitigation**: `requires-python` is 3.14 and CI uses 3.14.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Simplify id generation | Completed | — | 20261225-171028 |  |
| 2 | Update tests | Completed | — | 20261225-171028 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-170752_01_scripts_agent_tool_preparation.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164422_uuid7compat001_remove-python313-uuid7-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-170514
- **Evidence revision**: 0eba1328d1b561b39d5757043fd9119ab85fdd19
- **Related target files**: `scripts/agent/tool_preparation.py`, `tests/agent/test_tool_preparation.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/tool_preparation.py` | 1 | AC-1 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/test_tool_preparation.py` | 2 | AC-1 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-170752 -->
