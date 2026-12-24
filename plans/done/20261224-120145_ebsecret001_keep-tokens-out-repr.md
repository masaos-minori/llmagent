## Goal
- No rendering of EventBus configuration or authorization state prints a token.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `EventBusConfig` in `scripts/eventbus/config.py` is a plain dataclass with `auth_token`, `publisher_token`, `consumer_token`, `operator_token`, `monitoring_token`, and `admin_token`.
- Nothing under `scripts/eventbus/` sets `repr=False` or registers these values as secrets.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed for the six `EventBusConfig` fields.
- Missed by the Issue: `AuthzGeneration` in `scripts/eventbus/auth.py` renders `principals`, a dict keyed by raw token, so its repr also prints every token.

## Problem
Any log or traceback that renders the object prints the tokens.

## Reason for Change
Secrecy depends on nobody printing the object.

## Implementation Intent
Exclude the token fields and the token-keyed principal map from the dataclass repr.

## Requirements
- `REQ-001`: The repr of `EventBusConfig` contains no token value.
- `REQ-002`: The repr of `AuthzGeneration` contains no token value.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Modify: set `repr=False` on the six token fields. | The default repr prints them. | REQ-001; AC-1 | `EventBusConfig` token fields (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `scripts/eventbus/auth.py` | Modify: set `repr=False` on `AuthzGeneration.principals`. | The map is keyed by raw token. | REQ-002; AC-2 | `principals: dict[str, Principal]` (checked in Step 2) | `tests/eventbus/test_eventbus_auth.py` | Verified |
| `tests/eventbus/test_eventbus_config.py` | Modify: add the config repr test. | No test covers it. | REQ-001; AC-1 | existing config tests (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_eventbus_auth.py` | Modify: add the generation repr test. | No test covers it. | REQ-002; AC-2 | existing auth tests (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test builds a config with distinct token values and finds none in `repr`.
- `AC-2` (`REQ-002`): A test builds a generation and finds no token in `repr`.

## Tests
- repr of both dataclasses.

## Documentation Impact
None: no documented behavior changes.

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
| `scripts/eventbus/auth.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_auth.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`field(default="", repr=False)` on the six token fields of `EventBusConfig`, and `field(repr=False)` on `AuthzGeneration.principals`, whose keys are the raw tokens. Equality and construction are unchanged.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/eventbus/config.py`, `scripts/eventbus/auth.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_eventbus_auth.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/eventbus/test_eventbus_config.py tests/eventbus/test_eventbus_auth.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A later token field is added without the flag → **Mitigation**: The test iterates every field whose name ends in `token`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-125951 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121138_01_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121138_02_scripts_eventbus_auth.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115024_ebsecret001_keep-tokens-out-repr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120145
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/eventbus/config.py`, `scripts/eventbus/auth.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_eventbus_auth.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_auth.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_config.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_auth.py` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121138 -->
