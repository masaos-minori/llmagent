## Goal
- Reduce branching in the readiness derivation and config checks without changing behaviour.

## Priority
Medium

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: Vocabulary, messages and defaults.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`ruff check --select C901,PLR0911,PLR0912` reports `derive_readiness` (17), `_capability_states` (11), `_check_capacity_keys` (11), `apply_field_rule` (10 returns), `eventbus` `load_config` (11) and `_check_delivery_limits` (12).

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Extract helpers without changing check order or messages.

## Requirements
- `REQ-001`: The listed functions pass the C901, PLR0911 and PLR0912 checks.
- `REQ-002`: Behaviour, messages and check order are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/mcp_health_contract.py` | Modify: extract helpers from `derive_readiness` and `_capability_states`. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff C901 17 and 11 in `scripts/shared/mcp_health_contract.py` (checked in Step 3) | existing tests of the module | Verified |
| `scripts/shared/config_field_types.py` | Modify: replace the `apply_field_rule` chain with a table. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff PLR0911 10 in `scripts/shared/config_field_types.py` (checked in Step 3) | existing tests of the module | Verified |
| `scripts/shared/config_validator.py` | Modify: extract per-key checking from `_check_capacity_keys`. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff C901 11 in `scripts/shared/config_validator.py` (checked in Step 3) | existing tests of the module | Verified |
| `scripts/eventbus/config.py` | Modify: extract helpers from `load_config` and `_check_delivery_limits`. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff C901 11 and 12 in `scripts/eventbus/config.py` (checked in Step 3) | existing tests of the module | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The listed functions pass the C901, PLR0911 and PLR0912 checks.
- `AC-2` (`REQ-002`): Behaviour, messages and check order are unchanged.

## Tests
Full test run; ruff, mypy. (REQ-001, REQ-002)

## Documentation Impact
Regenerate references and manifests with `tools/generate_reference_table.py` when a documented symbol changes; otherwise no document change.

## Assumptions
- N/A: none

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | none | none | none | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/mcp_health_contract.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `scripts/shared/config_field_types.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `scripts/shared/config_validator.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `scripts/eventbus/config.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
Private helpers in the same module.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/shared/mcp_health_contract.py` (REQ-001)
   - [ ] Edit `scripts/shared/config_field_types.py` (REQ-001)
   - [ ] Edit `scripts/shared/config_validator.py` (REQ-001)
   - [ ] Edit `scripts/eventbus/config.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/mcp_health_contract.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |
| `scripts/shared/config_field_types.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |
| `scripts/shared/config_validator.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |
| `scripts/eventbus/config.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

## Risks
- **Risk**: a refactor changes check order or a message → **Mitigation**: existing tests stay unchanged and pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change | In Progress | — | — |  |
| 2 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-000122_01_scripts_shared_mcp_health_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000122_02_scripts_shared_config_field_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000122_03_scripts_shared_config_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000122_04_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235806_sharedcplx001_complex-shared-validation-functions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235941
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/shared/mcp_health_contract.py`, `scripts/shared/config_field_types.py`, `scripts/shared/config_validator.py`, `scripts/eventbus/config.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/mcp_health_contract.py` | 1 | AC-1 | N/A | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/mcp_health_contract.py` | 1 | AC-2 | N/A | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/config_field_types.py` | 1 | AC-1 | N/A | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/config_field_types.py` | 1 | AC-2 | N/A | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/config_validator.py` | 1 | AC-1 | N/A | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/config_validator.py` | 1 | AC-2 | N/A | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/eventbus/config.py` | 1 | AC-1 | N/A | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/eventbus/config.py` | 1 | AC-2 | N/A | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000122 -->
