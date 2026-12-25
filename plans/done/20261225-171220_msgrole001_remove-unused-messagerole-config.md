## Goal
- Remove the `MessageRoleConfig` setting that no code reads, so `allowed_roles` and `messages` are reported as unknown keys instead of being silently ignored.

## Priority
Low

## Scope
- **In-Scope**: The class, `AgentConfig.messages`, its payload exclusion and docstring paragraph, its validator key derivation, one test, generated reference tables.
- **Out-of-Scope**: Making session message roles configurable; `SessionMessageRepository._DEFAULT_VALID_ROLES`.
- **Dependencies**: N/A: none

## Background
`SessionMessageRepository` validates roles against its own `_DEFAULT_VALID_ROLES`. The config class is still declared, listed in the production validator's known keys, and excluded from the reload payload.

## Problem
`Explicit in code`: `rg -n 'cfg\.messages' scripts tests` returns nothing, and `rg -n 'MessageRoleConfig|allowed_roles' scripts tests config deploy tools` matches only `agent/config_dataclasses.py` and `agent/production_config_validator.py`. A configured `allowed_roles` value is accepted and then has no effect.

## Reason for Change
A setting that is accepted but ignored misleads operators and keeps special cases in the config builder and validator.

## Implementation Intent
Delete the class, the field, and each special case that exists only for it.

## Requirements
- `REQ-001`: Remove `MessageRoleConfig` and `AgentConfig.messages` with their special cases.
- `REQ-002`: Production validation reports `allowed_roles` and `messages` as unknown keys; accepted session roles do not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Delete `MessageRoleConfig`, its docstring line, and `AgentConfig.messages`. | Nothing reads the field. | `REQ-001`; AC-1 | `scripts/agent/config_dataclasses.py` `MessageRoleConfig`; no `cfg.messages` match in `scripts` and `tests` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_builders.py` | Delete `messages` from `_PAYLOAD_AGENT_FIELDS` and the `agent_config_payload` docstring sentence. | The excluded field no longer exists. | `REQ-001`; AC-1 | `scripts/agent/config_builders.py` `_PAYLOAD_AGENT_FIELDS` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/production_config_validator.py` | Delete `MessageRoleConfig` from `_get_valid_production_keys`. | It is the only source of the `allowed_roles` key. | `REQ-001`, `REQ-002`; AC-2 | `scripts/agent/production_config_validator.py` `_get_valid_production_keys` (checked in Step 3) | `tests/agent/test_production_config_validator.py` | Verified |
| `tests/agent/test_production_config_validator.py` | Add a test that `allowed_roles` and `messages` are unknown keys. | Pins the one observable difference. | `REQ-002`; AC-2 | `tests/agent/test_production_config_validator.py` `TestProductionConfigValidatorValidKeySetUnchanged` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session_message_repo.py` | Holds the roles actually enforced; unchanged. | `REQ-002` |
| `config/agent.toml` | Shipped configuration sets neither key. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no `MessageRoleConfig` or `allowed_roles` match remains in `scripts`.
- `AC-2` (`REQ-002`): a test shows both keys are reported unknown; standard configuration and reload tests pass.

## Tests
- (`REQ-002`) Parametrized unknown-key test for `allowed_roles` and `messages`.

## Documentation Impact
Regenerate the generated reference tables and manifest; no authored document names the setting.

## Assumptions
- Owner decision (take the recommended option): add no removed-key message. Verified that `config/`, `deploy/`, and this host's `/opt/llm/config/` set neither key; a deployment that does set one is refused by production validation with the key named.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/production_config_validator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_production_config_validator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B check: consumers are the three files listed plus generated tables; no `.messages` attribute reader exists. Compatibility impact: a config file carrying either key becomes a production validation error (stated by the Issue).

## Implementation steps
1. **Phase 1: Remove the class and field**
   - [ ] Delete the class, field, and docstring line (`REQ-001`; `scripts/agent/config_dataclasses.py`)
2. **Phase 2: Remove the builder special case**
   - [ ] Delete the payload exclusion (`REQ-001`; `scripts/agent/config_builders.py`)
3. **Phase 3: Remove the validator entry**
   - [ ] Delete the key derivation entry (`REQ-001`; `scripts/agent/production_config_validator.py`)
4. **Phase 4: Test**
   - [ ] Add the unknown-key test (`REQ-002`; `tests/agent/test_production_config_validator.py`)

### Release units
**Unit**: remove-message-role | **Phases**: 1, 2, 3 | **Reason**: the validator imports the class the first phase deletes.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/` | Unit and integration | `uv run pytest tests/agent tests/integration/test_standard_config_integration.py tests/shared/test_config_loader.py -q` | Pass | `tests/agent` 5922 passed |

## Risks
- **Risk**: An external deployed config sets a removed key and fails startup. → **Mitigation**: None set on this host; report it to the owner as deploy impact.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the class and field | Completed | — | 20261225-171433 |  |
| 2 | Remove the builder special case | Completed | — | 20261225-171433 |  |
| 3 | Remove the validator entry | Completed | — | 20261225-171433 |  |
| 4 | Test | Completed | — | 20261225-171433 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-171227_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-171227_02_scripts_agent_config_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-171227_03_scripts_agent_production_config_validator.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164420_msgrole001_remove-unused-messagerole-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-171220
- **Evidence revision**: 091ff37f9e7c123ac611f07b48b1d7cd936dc158
- **Related target files**: `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/config_dataclasses.py` | 1 | AC-1 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/config_builders.py` | 2 | AC-1 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/production_config_validator.py` | 3 | AC-2 | `tests/agent/test_production_config_validator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/production_config_validator.py` | 3 | AC-2 | `tests/agent/test_production_config_validator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/test_production_config_validator.py` | 4 | AC-2 | `tests/agent/test_production_config_validator.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-171227 -->
