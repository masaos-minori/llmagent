## Goal
- Delete `scripts/eventbus/json_utils.py` and use `shared.json_utils`.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The `orjson` call in `route_helpers.py` and stored timestamp formats.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
EventBus duplicates `dumps()`, `now_iso()` and the timestamp format of the shared helpers.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Import the shared helpers, format the retry time with `format_iso_utc()`, delete the local module.

## Requirements
- `REQ-001`: EventBus uses `shared.json_utils` and the local module and its test are deleted.
- `REQ-002`: Serialized JSON and timestamp strings are byte-identical, including `option=None`.
- `REQ-003`: Documents no longer name the deleted module.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/ack_route.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/admin_route.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/admin_route.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/app.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/app.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/authz_ttl.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/authz_ttl.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/dlq_repo.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/dlq_repo.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/publish_route.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/publish_route.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/replay_route.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/replay_route.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/retention.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/retention.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/subscribe_route.py` | Modify: import from `shared.json_utils`. | Imports the duplicate module. | `REQ-001` | `scripts/eventbus/subscribe_route.py` `eventbus.json_utils` (checked in Step 2) | AC-1 search | Verified |
| `scripts/eventbus/dlq.py` | Modify: import `now_iso` and `format_iso_utc` from `shared.json_utils` and use the latter in `_iso_after()`. | Third copy of the format string. | `REQ-001`, `REQ-002` | `scripts/eventbus/dlq.py` `_iso_after` (checked in Step 2) | `tests/eventbus/test_eventbus_dlq_outbox.py` | Verified |
| `scripts/eventbus/json_utils.py` | Delete: duplicate of the shared helpers. | Second owner of the format. | `REQ-001` | `scripts/eventbus/json_utils.py` `now_iso` (checked in Step 2) | AC-1 search | Verified |
| `tests/eventbus/test_eventbus_json_utils.py` | Delete: tests the deleted module. | Its format assertions move to the shared tests. | `REQ-001` | `from eventbus.json_utils import` (checked in Step 2) | itself | Verified |
| `tests/shared/test_json_utils.py` | Modify: add the `option=None` output and the bounded current-time assertions. | Keeps coverage the deleted test held. | `REQ-002` | `class TestNowIso` (checked in Step 2) | itself | Verified |
| `tests/eventbus/test_eventbus_health.py` | Modify: import `now_iso` from `shared.json_utils`. | Imports the deleted module. | `REQ-001` | `from eventbus.json_utils import now_iso` (checked in Step 2) | itself | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify: name `shared/json_utils.py` in the timestamp note. | Names the deleted module. | `REQ-003` | timestamp note (checked in Step 2) | documentation gates | Verified |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify: regenerate the reference table. | Lists the deleted module. | `REQ-003` | `scripts/eventbus/json_utils.py` row (checked in Step 2) | documentation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/json_utils.py` | Replacement helpers. | `REQ-001` |
| `.importlinter` | Contract `eventbus-is-isolated` allows `eventbus -> shared`. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'eventbus.json_utils|eventbus/json_utils' scripts tests docs/24_eventbus docs/41_db` returns no hit.
- `AC-2` (`REQ-002`): A before-and-after comparison of `dumps` and timestamp output shows identical bytes.
- `AC-3` (`REQ-003`): `uv run python tools/generate_reference_table.py --check` passes for the EventBus reference.

## Tests
`uv run pytest tests/eventbus tests/shared -q` (`REQ-001`).

## Documentation Impact
The schema reference timestamp note and the generated EventBus API reference.

## Assumptions
- No deployment runs EventBus without `scripts/shared`; the service already imports `shared.config_loader`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/admin_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/app.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/authz_ttl.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/dlq_repo.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/publish_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/replay_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/subscribe_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/dlq.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/json_utils.py` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_json_utils.py` | Delete | Low | N/A | N/A | not applicable (not deployed) |
| `tests/shared/test_json_utils.py` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Use the shared owner; do not change serialization options.

## Implementation steps
1. **Phase 1: ack_route.py**
   - [ ] Update `scripts/eventbus/ack_route.py` as its target row states (`REQ-001`)
2. **Phase 2: admin_route.py**
   - [ ] Update `scripts/eventbus/admin_route.py` as its target row states (`REQ-001`)
3. **Phase 3: app.py**
   - [ ] Update `scripts/eventbus/app.py` as its target row states (`REQ-001`)
4. **Phase 4: authz_ttl.py**
   - [ ] Update `scripts/eventbus/authz_ttl.py` as its target row states (`REQ-001`)
5. **Phase 5: dlq_repo.py**
   - [ ] Update `scripts/eventbus/dlq_repo.py` as its target row states (`REQ-001`)
6. **Phase 6: publish_route.py**
   - [ ] Update `scripts/eventbus/publish_route.py` as its target row states (`REQ-001`)
7. **Phase 7: replay_route.py**
   - [ ] Update `scripts/eventbus/replay_route.py` as its target row states (`REQ-001`)
8. **Phase 8: retention.py**
   - [ ] Update `scripts/eventbus/retention.py` as its target row states (`REQ-001`)
9. **Phase 9: subscribe_route.py**
   - [ ] Update `scripts/eventbus/subscribe_route.py` as its target row states (`REQ-001`)
10. **Phase 10: dlq.py**
   - [ ] Update `scripts/eventbus/dlq.py` as its target row states (`REQ-001`, `REQ-002`)
11. **Phase 11: json_utils.py**
   - [ ] Update `scripts/eventbus/json_utils.py` as its target row states (`REQ-001`)
12. **Phase 12: test_eventbus_json_utils.py**
   - [ ] Update `tests/eventbus/test_eventbus_json_utils.py` as its target row states (`REQ-001`)
13. **Phase 13: test_json_utils.py**
   - [ ] Update `tests/shared/test_json_utils.py` as its target row states (`REQ-002`)
14. **Phase 14: test_eventbus_health.py**
   - [ ] Update `tests/eventbus/test_eventbus_health.py` as its target row states (`REQ-001`)
15. **Phase 15: db_02_architecture_and_schema-schema-reference.md**
   - [ ] Update `docs/41_db/db_02_architecture_and_schema-schema-reference.md` as its target row states (`REQ-003`)
16. **Phase 16: eventbus_08_reference_api.md**
   - [ ] Update `docs/24_eventbus/eventbus_08_reference_api.md` as its target row states (`REQ-003`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Unit | `uv run pytest tests/eventbus tests/shared -q` | pass | Passing before the change (CI state of HEAD) |

## Risks
- **Risk**: Output differs for some value. → **Mitigation**: Compare both implementations over sample values before deleting the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `ack_route.py` | Completed | — | 20261225-201159 |  |
| 2 | Update `admin_route.py` | Completed | — | 20261225-201159 |  |
| 3 | Update `app.py` | Completed | — | 20261225-201159 |  |
| 4 | Update `authz_ttl.py` | Completed | — | 20261225-201159 |  |
| 5 | Update `dlq_repo.py` | Completed | — | 20261225-201159 |  |
| 6 | Update `publish_route.py` | Completed | — | 20261225-201159 |  |
| 7 | Update `replay_route.py` | Completed | — | 20261225-201159 |  |
| 8 | Update `retention.py` | Completed | — | 20261225-201159 |  |
| 9 | Update `subscribe_route.py` | Completed | — | 20261225-201159 |  |
| 10 | Update `dlq.py` | Completed | — | 20261225-201159 |  |
| 11 | Update `json_utils.py` | Completed | — | 20261225-201159 |  |
| 12 | Update `test_eventbus_json_utils.py` | Completed | — | 20261225-201159 |  |
| 13 | Update `test_json_utils.py` | Completed | — | 20261225-201159 |  |
| 14 | Update `test_eventbus_health.py` | Completed | — | 20261225-201159 |  |
| 15 | Update `db_02_architecture_and_schema-schema-reference.md` | Completed | — | 20261225-201159 |  |
| 16 | Update `eventbus_08_reference_api.md` | Completed | — | 20261225-201159 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-200814_01_scripts_eventbus_ack_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-200814_02_scripts_eventbus_admin_route.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-200814_03_scripts_eventbus_app.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-200814_04_scripts_eventbus_authz_ttl.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-200814_05_scripts_eventbus_dlq_repo.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-200814_06_scripts_eventbus_publish_route.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-200814_07_scripts_eventbus_replay_route.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-200814_08_scripts_eventbus_retention.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261225-200814_09_scripts_eventbus_subscribe_route.py.md | 9 | Procedure | Completed | — | — |
| implementations/20261225-200814_10_scripts_eventbus_dlq.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261225-200814_11_scripts_eventbus_json_utils.py.md | 11 | Procedure | Completed | — | — |
| implementations/20261225-200814_12_tests_eventbus_test_eventbus_json_utils.py.md | 12 | Procedure | Completed | — | — |
| implementations/20261225-200814_13_tests_shared_test_json_utils.py.md | 13 | Procedure | Completed | — | — |
| implementations/20261225-200814_14_tests_eventbus_test_eventbus_health.py.md | 14 | Procedure | Completed | — | — |
| implementations/20261225-200814_15_docs_41_db_db_02_architecture_and_schema-schema-reference.md.md | 15 | Procedure | Completed | — | — |
| implementations/20261225-200814_16_docs_24_eventbus_eventbus_08_reference_api.md.md | 16 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170231_ebjson001_replace-eventbus-json-utils.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-200808
- **Evidence revision**: c6ec8b4b2e21c57cdef3b37081ca3e265fb6eca2
- **Related target files**: `scripts/eventbus/ack_route.py`, `scripts/eventbus/admin_route.py`, `scripts/eventbus/app.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/dlq_repo.py`, `scripts/eventbus/publish_route.py`, `scripts/eventbus/replay_route.py`, `scripts/eventbus/retention.py`, `scripts/eventbus/subscribe_route.py`, `scripts/eventbus/dlq.py`, `scripts/eventbus/json_utils.py`, `tests/eventbus/test_eventbus_json_utils.py`, `tests/shared/test_json_utils.py`, `tests/eventbus/test_eventbus_health.py`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/24_eventbus/eventbus_08_reference_api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/ack_route.py` | 1 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/admin_route.py` | 2 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/app.py` | 3 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/authz_ttl.py` | 4 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/dlq_repo.py` | 5 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/publish_route.py` | 6 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/replay_route.py` | 7 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/retention.py` | 8 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/subscribe_route.py` | 9 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/dlq.py` | 10 | AC-1 | `tests/eventbus/test_eventbus_dlq_outbox.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/dlq.py` | 10 | AC-2 | `tests/eventbus/test_eventbus_dlq_outbox.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/json_utils.py` | 11 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/eventbus/test_eventbus_json_utils.py` | 12 | AC-1 | `tests/eventbus/test_eventbus_json_utils.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/shared/test_json_utils.py` | 13 | AC-2 | `tests/shared/test_json_utils.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/eventbus/test_eventbus_health.py` | 14 | AC-1 | `tests/eventbus/test_eventbus_health.py` | Explicit in issue |
| REQ-003 | Issue Required Changes / Constraints | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 15 | AC-3 | `AC-3` | Explicit in issue |
| REQ-003 | Issue Required Changes / Constraints | `docs/24_eventbus/eventbus_08_reference_api.md` | 16 | AC-3 | `AC-3` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-200814 -->
