## Goal
- A Consumer credential can act only as the one `consumer_id` it is bound to.

## Priority
High

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: issue ebsecret001 is implemented first (same token fields).

## Background
- `scripts/eventbus/auth.py` expands the whole `consumer_authorization` map into one set of `(consumer_id, topic)` pairs and grants it to the single CONSUMER principal.
- `EventBusConfig` has one `consumer_token`.
- ADR-013 INV-02 says a caller must not act as another `consumer_id`; eventbus_07 says a consumer process needs its own `consumer_token`.
- `config/eventbus.toml` ships `consumer_token = ""`, so nothing is exposed until a real credential and map are configured.
- `tests/eventbus/test_eventbus_subscribe.py` accepts `200` or `403` in `test_subscribe_principal_ownership_validation` and `200` or `409` in `test_subscribe_delivery_verification`, so neither fails on an ownership violation.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: `_build_principal_map` grants every configured pair to the one CONSUMER principal; the code comment claiming otherwise is wrong.
- Missed by the Issue: the runtime admin update (`admin_route.py`) builds the same map, so it can add a second consumer while a shared token exists, and `deploy/load_env.sh` enumerates token fields.
- `config/eventbus.toml` ships no token, so no shipped configuration is exposed.

## Problem
With two consumers in the map, either one can subscribe, ACK, or NACK as the other.

## Reason for Change
An invariant of an accepted ADR does not hold, and the tests that name it cannot fail.

## Implementation Intent
Add one credential per consumer and refuse a shared Consumer credential when more than one consumer is configured.

## Requirements
- `REQ-001`: With two consumers in the map, neither credential can subscribe, ACK, or NACK as the other (403).
- `REQ-002`: A shared `consumer_token` with two or more consumers fails startup, and an admin update that would create that state answers 422 and publishes nothing.
- `REQ-003`: The permissive assertions expect one status each.
- `REQ-004`: ADR-013, eventbus_07, and the shipped config comments state the binding rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/auth.py` | Modify: build one principal per consumer credential and reject the shared credential for several consumers. | All grants go to one principal. | REQ-001, REQ-002; AC-1, AC-2 | `_build_principal_map` (checked in Step 2) | `tests/eventbus/test_eventbus_consumer_authorization.py` | Verified |
| `scripts/eventbus/config.py` | Modify: add and validate `consumer_tokens`, hidden from repr. | The schema has no per-consumer credential. | REQ-001; AC-1 | `_KNOWN_CONFIG_KEYS`, `_TOKEN_CONFIG_KEYS` (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `scripts/eventbus/admin_route.py` | Modify: answer 422 when the new map cannot be built. | The build can now raise on a runtime update. | REQ-002; AC-2 | `_build_principal_map(new_config)` is unguarded (checked in Step 2) | `tests/eventbus/test_admin_topics_authorization.py` | Verified |
| `deploy/load_env.sh` | Modify: include per-consumer tokens in the preflight. | The preflight lists token fields by name. | REQ-001; AC-1 | token-field tuple (checked in Step 2) | `tests/deploy/test_load_env_gate.py` | Verified |
| `config/eventbus.toml` | Modify: document the new key. | Operators configure from these comments. | REQ-004; AC-4 | `consumer_token` comment block (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/eventbus_helpers.py` | Modify: give each test consumer its own token and select headers by consumer_id. | The shared test credential becomes invalid. | REQ-001; AC-1 | `eventbus_test_tokens` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_eventbus_consumer_authorization.py` | Modify: add the two-consumer and refusal cases. | INV-02 contract tests live here. | REQ-001, REQ-002; AC-1, AC-2 | `TestConsumerPrincipalBinding` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify: replace the two permissive assertions. | They cannot fail on a violation. | REQ-003; AC-3 | `in (200, 403)` and `in (200, 409)` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_eventbus_config.py` | Modify: cover the new key. | New validation. | REQ-001; AC-1 | config tests (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_admin_topics_authorization.py` | Modify: cover the 422 refusal. | New route behavior. | REQ-002; AC-2 | admin tests (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/eventbus/test_eventbus_restart_resume.py` | Modify: present each consumer's own token. | It uses several consumer ids. | REQ-001; AC-1 | consumer headers (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/deploy/test_load_env_gate.py` | Modify: cover per-consumer tokens in the preflight. | The preflight changes. | REQ-001; AC-1 | preflight tests (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify: state the per-consumer credential rule, after owner approval. | Decision Details name a single `consumer_token`. | REQ-004; AC-4 | Decision Details 1 and 6 (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify: document the key and the limit. | It states the credential setup. | REQ-004; AC-4 | token configuration section (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Route that applies the decision | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A two-consumer test gets 403 for every cross-consumer call.
- `AC-2` (`REQ-002`): Startup and admin-update tests cover the refusal.
- `AC-3` (`REQ-003`): `test_eventbus_subscribe.py` asserts a single status in both named tests.
- `AC-4` (`REQ-004`): The documents describe `consumer_tokens` and the single-consumer limit of `consumer_token`.

## Tests
- Cross-consumer 403 for subscribe, ACK, and NACK; startup and admin refusal; full EventBus suite.

## Documentation Impact
ADR-013 (owner approval required before the text changes) and eventbus_07.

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
| `scripts/eventbus/auth.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/admin_route.py` | Modify | Low | N/A | N/A | rsynced |
| `deploy/load_env.sh` | Modify | Low | N/A | N/A | rsynced |
| `config/eventbus.toml` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/eventbus_helpers.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_consumer_authorization.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_admin_topics_authorization.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_restart_resume.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/deploy/test_load_env_gate.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low | N/A | N/A | not applicable |

## Design
New optional key `consumer_tokens` (table: consumer_id -> token, `${ENV:}` allowed). Each token yields a CONSUMER principal holding only that consumer's topic grants. `consumer_token` stays valid only while `consumer_authorization` names at most one consumer_id; otherwise the principal-map build raises `SharedConsumerTokenError` (a `ValueError` subclass), which fails startup and makes the runtime admin update answer 422 and keep the generation in force. The admin route catches only that class: `test_admin_topics_authorization.py` pins that any other build `ValueError` stays a 500. Without the owner's approval of the ADR text, the ADR procedure stays open while the code ships. The duplicate-token guard, the deploy preflight, and `repr=False` cover the new tokens. ADR-013 Decision Details 1 and 6 name the credential shape, so their text changes only with the owner's approval recorded in the ADR.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003, REQ-004; `scripts/eventbus/auth.py`, `scripts/eventbus/config.py`, `scripts/eventbus/admin_route.py`, `deploy/load_env.sh`, `config/eventbus.toml`, `tests/eventbus/eventbus_helpers.py`, `tests/eventbus/test_eventbus_consumer_authorization.py`, `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_restart_resume.py`, `tests/deploy/test_load_env_gate.py`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/eventbus tests/deploy/test_load_env_gate.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An existing deployment with several consumers and one token stops starting → **Mitigation**: The error names the key to set; the shipped config has no token.
- **Risk**: Other EventBus tests use a second consumer id → **Mitigation**: Run the whole `tests/eventbus` suite; add a missing file to the Plan by amendment.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-135422 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121208_01_scripts_eventbus_auth.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_02_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_03_scripts_eventbus_admin_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_04_deploy_load_env.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_05_config_eventbus.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_06_tests_eventbus_eventbus_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_08_tests_eventbus_test_eventbus_subscribe.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_11_tests_eventbus_test_eventbus_restart_resume.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_13_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121208_14_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115021_ebauthz001_bind-consumer-credential-identity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120152
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/eventbus/auth.py`, `scripts/eventbus/config.py`, `scripts/eventbus/admin_route.py`, `deploy/load_env.sh`, `config/eventbus.toml`, `tests/eventbus/eventbus_helpers.py`, `tests/eventbus/test_eventbus_consumer_authorization.py`, `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_restart_resume.py`, `tests/deploy/test_load_env_gate.py`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-1, AC-2 | `tests/eventbus/test_eventbus_consumer_authorization.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-1, AC-2 | `tests/eventbus/test_eventbus_consumer_authorization.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/admin_route.py` | 1 | AC-2 | `tests/eventbus/test_admin_topics_authorization.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `deploy/load_env.sh` | 1 | AC-1 | `tests/deploy/test_load_env_gate.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes | `config/eventbus.toml` | 1 | AC-4 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/eventbus_helpers.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_consumer_authorization.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_consumer_authorization.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/eventbus/test_eventbus_subscribe.py` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_config.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_admin_topics_authorization.py` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_restart_resume.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/deploy/test_load_env_gate.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-004 | Required Changes | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 1 | AC-4 | targeted tests | Confirmed by repository evidence |
| REQ-004 | Required Changes | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 1 | AC-4 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121208 -->
