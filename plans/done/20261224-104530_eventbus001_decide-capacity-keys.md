## Goal
- Every EventBus capacity key limits what its name says or no longer exists.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- The eventbus configuration documentation records both as known gaps.

Adversarial verification (2026-12-24):
- Confirmed: `publish_rate` is read and validated in `config.py` and used nowhere; no shipped configuration file sets it.
- Confirmed: `subscriber_count` is used only for the `subscribers_at_capacity` health reason; `/subscribe` accepts further subscribers.
- Unknown configuration keys fail startup, so removing `publish_rate` stops a host whose file still sets it.
- No requirement in ADR-006 asks for a publish rate limit.

## Problem
The keys look like capacity limits and limit nothing.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Remove the unused `publish_rate` and enforce `subscriber_count` at subscription time.

## Requirements
- `REQ-001`: `publish_rate` is not a configuration key.
- `REQ-002`: `/subscribe` rejects a new subscriber with 503 at capacity and writes no offset.
- `REQ-003`: The documents and ADR-006 state both facts.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Modify: delete `publish_rate` from the fields, known keys, types, parsing, and validation. | Nothing reads it. | REQ-001; AC-1 | `rg publish_rate scripts` (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `scripts/eventbus/subscribe_route.py` | Modify: map `SubscriberLimitReachedError` to 503. | The route owns the HTTP answer. | REQ-002; AC-2 | `broker.subscribe` call in `subscribe` (checked in Step 2) | `tests/eventbus/test_eventbus_subscribe.py` | Verified |
| `tests/eventbus/test_eventbus_config.py` | Modify: replace the `publish_rate` cases with an unknown-key case. | They test a removed key. | REQ-001; AC-1 | `rg publish_rate tests/eventbus` (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify: add at-capacity and duplicate cases. | No test covers admission. | REQ-002; AC-2 | existing subscribe tests (checked in Step 2) | `tests/eventbus/test_eventbus_subscribe.py` | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify: describe the cap and remove `publish_rate`, including the capacity sentence on replay. | It records the two gaps. | REQ-003; AC-3 | `rg subscriber_count docs/24_eventbus` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify: note the admission limit beside the `subscribers_at_capacity` alert condition. | The ADR lists the health reason only. | REQ-003; AC-3 | the alert conditions bullet (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/eventbus/broker.py` | Modify: keep `subscriber_count` and raise `SubscriberLimitReachedError` after the duplicate check. | A check in the route would answer 503 to a duplicate consumer at capacity. | REQ-002; AC-2 | `EventBroker.subscribe` (checked in Step 2) | `tests/eventbus/test_eventbus_broker.py` | Verified |
| `tests/eventbus/test_eventbus_broker.py` | Modify: add limit and duplicate-at-limit cases. | The broker holds the rule. | REQ-002; AC-2 | existing broker tests (checked in Step 2) | `tests/eventbus/test_eventbus_broker.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/broker.py` | Source of the active count | REQ-002 |
| `scripts/eventbus/health_route.py` | The capacity reason | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A configuration containing `publish_rate` fails as an unknown key.
- `AC-2` (`REQ-002`): With the capacity reached, a new consumer gets 503 and a duplicate consumer gets 409; offsets are unchanged.
- `AC-3` (`REQ-003`): eventbus_07 and ADR-006 describe the rejection and no longer mention a known gap for these keys.

## Tests
- Admission and configuration cases; the existing health cases.

## Documentation Impact
eventbus_07 and ADR-006.

## Assumptions
- No shipped configuration file sets `publish_rate`.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/eventbus/subscribe_route.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`EventBroker.subscribe` holds the cap: after the duplicate-consumer check it raises `SubscriberLimitReachedError` when the active count has reached `subscriber_count`, so a duplicate keeps 409 and the check and registration are atomic. `/subscribe` maps the error to 503. No consumer offset is written before that call. The health reason is unchanged.

Amended 2026-12-24 by adversarial verification before procedure generation.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003; `scripts/eventbus/config.py`, `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_eventbus_subscribe.py`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `scripts/eventbus/broker.py`, `tests/eventbus/test_eventbus_broker.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/eventbus/test_eventbus_config.py tests/eventbus/test_eventbus_subscribe.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A deployment with more consumers than `subscriber_count` (default 10) is now rejected → **Mitigation**: The documents say to raise the value; the health reason already reported this state.
- **Risk**: A host file that sets `publish_rate` stops at startup → **Mitigation**: The error names the unknown key.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-105604 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-105107_01_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105107_02_scripts_eventbus_subscribe_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105107_05_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105107_06_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-105107_07_scripts_eventbus_broker.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095523_eventbus001_decide-capacity-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-104530
- **Evidence revision**: e67ed525a07f441060c1effb98971637596fdb5e
- **Related target files**: `scripts/eventbus/config.py`, `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_eventbus_subscribe.py`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/subscribe_route.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_subscribe.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_eventbus_config.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_subscribe.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_subscribe.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-105107 -->
