## Goal
- Each listed default has exactly one definition in code.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: issues ebauthz001 and cfgfloat001 are implemented first (same file).

## Background
- `scripts/eventbus/config.py` states each default on the dataclass and again as a `data.get` fallback; `config/eventbus.toml` restates them.
- `pending_timeout_minutes = 10` is in `agent/config_dataclasses.py` and `shared/mcp_dedup_config.py`.
- The terminate timeout `5.0` is a constant in `agent/http_lifecycle.py` and a literal default in `agent/http_lifecycle_process_terminator.py`.
- `scripts/audit_store/writer_config.py` already takes its defaults from constants.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed; the EventBus fallbacks currently equal the dataclass defaults, so this is drift risk only, with no present defect.
- The `toml` restatement is operator configuration and is out of scope.

## Problem
Changing one copy silently leaves the others.

## Reason for Change
The copies can drift without any check.

## Implementation Intent
Let the dataclass or one constant own each default and remove the repeated literals.

## Requirements
- `REQ-001`: The EventBus loader holds no fallback literal for an optional key.
- `REQ-002`: `pending_timeout_minutes` and the terminate timeout each have one definition, with unchanged values.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Modify: remove the `data.get` fallbacks of optional keys. | They repeat the dataclass defaults. | REQ-001; AC-1 | `cfg = EventBusConfig(...)` (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `tests/eventbus/test_eventbus_config.py` | Modify: add the minimal-file comparison. | No test compares all defaults. | REQ-001; AC-1 | existing config tests (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/config_dataclasses.py` | Modify: use the shared constant. | Literal `10` repeats it. | REQ-002; AC-2 | `pending_timeout_minutes` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/http_lifecycle_process_terminator.py` | Modify: define the timeout constant and use it. | Literal `5.0` repeats it. | REQ-002; AC-2 | `timeout: float = 5.0` (checked in Step 2) | `tests/agent/test_http_lifecycle_process_terminator.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify: import the constant. | It defines the same value. | REQ-002; AC-2 | `TERMINATE_TIMEOUT_SEC` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test loads a minimal file and compares every field with the dataclass default.
- `AC-2` (`REQ-002`): Existing tests pass unchanged.

## Tests
- Default equality and the existing suites.

## Documentation Impact
None: no document names the defining module.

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
| `scripts/eventbus/config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/config_dataclasses.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/http_lifecycle_process_terminator.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/http_lifecycle.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`load_config` passes only the keys present in the file to `EventBusConfig`, so the dataclass defaults apply. `agent/config_dataclasses.py` uses `DEFAULT_PENDING_TIMEOUT_MINUTES`. The process terminator defines the terminate timeout constant and `http_lifecycle.py` imports it, which avoids an import cycle. `config/eventbus.toml` is operator configuration, not a code default.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/eventbus/config.py`, `tests/eventbus/test_eventbus_config.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/eventbus/test_eventbus_config.py tests/agent/test_config_builders.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A default silently changes → **Mitigation**: The current fallbacks were compared with the dataclass defaults and match.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130152 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121445_01_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121445_03_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121445_04_scripts_agent_http_lifecycle_process_terminator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121445_05_scripts_agent_http_lifecycle.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115030_cfgdefault001_single-owner-config-defaults.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120225
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/eventbus/config.py`, `tests/eventbus/test_eventbus_config.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_config.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/config_dataclasses.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_process_terminator.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_process_terminator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121445 -->
