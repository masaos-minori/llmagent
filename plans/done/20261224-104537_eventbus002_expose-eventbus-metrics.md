## Goal
- A Monitoring principal can read EventBus counters, including publish, ACK, NACK, and DLQ promotion.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after eventbus001, which edits eventbus_07 and ADR-006.

## Background
- ADR-006 records this as a known gap.

Adversarial verification (2026-12-24):
- Confirmed: the failure, outbox, contention, and slow-consumer metrics exist in the default `prometheus_client` registry, and no route exposes them.
- Confirmed: publish, ACK, NACK, and DLQ promotion have no counter.
- No scraper configuration exists in this repository; the endpoint is useful only to a deployment that adds one. The priority stays Low.
- A new protected route must appear in the ADR-013 role table and in the authorization tests.

## Problem
The counters that exist cannot be scraped.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Add the four missing counters and expose the default Prometheus registry on an authenticated route.

## Requirements
- `REQ-001`: Publish, ACK, NACK, and DLQ promotion are counted after a successful write.
- `REQ-002`: `GET /metrics` returns the registry to the Monitoring role only.
- `REQ-003`: The route tables, the manifest, and the documents include the route.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/health_route.py` | Modify: add the `GET /metrics` route. | No route serves the registry. | REQ-002; AC-2 | `rg '/metrics' scripts/eventbus` finds nothing (checked in Step 2) | `tests/eventbus/test_eventbus_auth.py` | Verified |
| `scripts/eventbus/publish_route.py` | Modify: add the publish counter. | Publishes are not counted. | REQ-001; AC-1 | existing counter in the module (checked in Step 2) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `scripts/eventbus/ack_route.py` | Modify: add the ACK and NACK counters. | These are not counted. | REQ-001; AC-1 | `_do_ack` and `nack` (checked in Step 2) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/eventbus/test_eventbus_route_registry.py` | Modify: add the route and its role to the expected tables. | The registry test locks the route set. | REQ-003; AC-3 | `EXPECTED_ROUTES` (checked in Step 2) | `tests/eventbus/test_eventbus_route_registry.py` | Verified |
| `tests/eventbus/test_eventbus_auth.py` | Modify: add the 401, 403, and 200 cases. | Authorization of the new route must be locked. | REQ-002; AC-2 | the production route wiring cases (checked in Step 2) | `tests/eventbus/test_eventbus_auth.py` | Verified |
| `tests/eventbus/test_eventbus_health.py` | Modify: add counter increment cases. | No test reads these counters. | REQ-001; AC-1 | existing health tests (checked in Step 2) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `registry/manifests/eventbus_api.yaml` | Modify: regenerate with the reference generator. | The manifest records routes and roles. | REQ-003; AC-3 | `tools/generate_reference_table.py --manifests` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify: add GET `/metrics` to the Monitoring routes. | The ADR lists routes per role. | REQ-003; AC-3 | Decision Detail 2 (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify: remove the metrics known gap and name the counters. | It records the gap. | REQ-003; AC-3 | the metrics bullet (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify: replace the no-scrape-endpoint statement. | It says no endpoint is served. | REQ-003; AC-3 | `rg 'scrape' docs/24_eventbus` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/eventbus/dlq.py` | Modify: add the DLQ promotion counter to both promotion paths. | The sweep promotes without passing through the NACK route. | REQ-001; AC-1 | `_shared_promote` and `_shared_promote_single` (checked in Step 2) | `tests/eventbus/test_eventbus_health.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/auth.py` | `require_role` | REQ-002 |
| `scripts/eventbus/dlq.py` | Existing counter naming | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each operation raises its counter by one; a duplicate or rejected request does not.
- `AC-2` (`REQ-002`): `/metrics` returns 401 without a token, 403 for other roles, and 200 with the counter names for Monitoring.
- `AC-3` (`REQ-003`): ADR-006, ADR-013, and eventbus_07 describe the route; the known gap is removed.

## Tests
- Counter, authorization, and route registry cases.

## Documentation Impact
ADR-006, ADR-013, and eventbus_07.

## Assumptions
- Adding a route to a role does not change the role model of ADR-013.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/health_route.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/publish_route.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/ack_route.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_route_registry.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_auth.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low | N/A | N/A | rsynced |
| `registry/manifests/eventbus_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Publish, ACK, and NACK counters live in their route modules and count only a new write (not a duplicate publish or an already-acked ACK). The DLQ promotion counter lives in `dlq.py` and counts both promotion paths, the inline `_shared_promote_single` and the sweep `_shared_promote`, under their rowcount guard. `GET /metrics` sits beside `/health` with `require_role(Role.MONITORING)` and returns `generate_latest()` with its content type.

Amended 2026-12-24 by adversarial verification before procedure generation.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003; `scripts/eventbus/health_route.py`, `scripts/eventbus/publish_route.py`, `scripts/eventbus/ack_route.py`, `tests/eventbus/test_eventbus_route_registry.py`, `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_health.py`, `registry/manifests/eventbus_api.yaml`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, `scripts/eventbus/dlq.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/eventbus/test_eventbus_route_registry.py tests/eventbus/test_eventbus_auth.py tests/eventbus/test_eventbus_health.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Metrics expose operational volume → **Mitigation**: Only the Monitoring role can read them, as for `/health`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-105934 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-105116_01_scripts_eventbus_health_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_02_scripts_eventbus_publish_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_03_scripts_eventbus_ack_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_04_tests_eventbus_test_eventbus_route_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_06_tests_eventbus_test_eventbus_health.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_07_registry_manifests_eventbus_api.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_08_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_09_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_10_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105116_11_scripts_eventbus_dlq.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095524_eventbus002_expose-eventbus-metrics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-104537
- **Evidence revision**: e67ed525a07f441060c1effb98971637596fdb5e
- **Related target files**: `scripts/eventbus/health_route.py`, `scripts/eventbus/publish_route.py`, `scripts/eventbus/ack_route.py`, `tests/eventbus/test_eventbus_route_registry.py`, `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_health.py`, `registry/manifests/eventbus_api.yaml`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes | `scripts/eventbus/health_route.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_auth.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/publish_route.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_health.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/ack_route.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_health.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/eventbus/test_eventbus_route_registry.py` | 1 | AC-3 | `tests/eventbus/test_eventbus_route_registry.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_auth.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_auth.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_health.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_health.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `registry/manifests/eventbus_api.yaml` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-105116 -->
