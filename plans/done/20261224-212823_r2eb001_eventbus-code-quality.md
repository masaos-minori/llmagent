## Goal
- Event Bus handlers are split into smaller functions and use Python idiom.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Refactor ack_route.py | Apply the flatter idiom. Narrow `Any` where a concrete type exists. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/admin_route.py` | Refactor admin_route.py | Narrow `Any` where a concrete type exists. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/app.py` | Refactor app.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/auth.py` | Refactor auth.py | Narrow `Any` where a concrete type exists. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/authz_ttl.py` | Refactor authz_ttl.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/broker.py` | Refactor broker.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/config.py` | Refactor config.py | Name the constant. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/delivery_repo.py` | Refactor delivery_repo.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/dlq.py` | Refactor dlq.py | Apply the flatter idiom. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/health_route.py` | Refactor health_route.py | Name the constant. Narrow `Any` where a concrete type exists. Split the long function. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/publish_route.py` | Refactor publish_route.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/replay_route.py` | Refactor replay_route.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/retention.py` | Refactor retention.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/route_helpers.py` | Refactor route_helpers.py | Name the constant. Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/subscribe_route.py` | Refactor subscribe_route.py | Chain the exception cause. Narrow `Any` where a concrete type exists. Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/eventbus` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/ack_route.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/eventbus` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/eventbus`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: Any stays on route return annotations, authz_sweep_loop, and the app.state accessors.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/ack_route.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/admin_route.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/app.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/auth.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/authz_ttl.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/broker.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/config.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/delivery_repo.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/dlq.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/health_route.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/publish_route.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/replay_route.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/retention.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/route_helpers.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/subscribe_route.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor ack_route.py (`scripts/eventbus/ack_route.py`; REQ-001)
   - [x] Refactor admin_route.py (`scripts/eventbus/admin_route.py`; REQ-001)
   - [x] Refactor app.py (`scripts/eventbus/app.py`; REQ-001)
   - [x] Refactor auth.py (`scripts/eventbus/auth.py`; REQ-001)
   - [x] Refactor authz_ttl.py (`scripts/eventbus/authz_ttl.py`; REQ-001)
   - [x] Refactor broker.py (`scripts/eventbus/broker.py`; REQ-001)
   - [x] Refactor config.py (`scripts/eventbus/config.py`; REQ-001)
   - [x] Refactor delivery_repo.py (`scripts/eventbus/delivery_repo.py`; REQ-001)
   - [x] Refactor dlq.py (`scripts/eventbus/dlq.py`; REQ-001)
   - [x] Refactor health_route.py (`scripts/eventbus/health_route.py`; REQ-001)
   - [x] Refactor publish_route.py (`scripts/eventbus/publish_route.py`; REQ-001)
   - [x] Refactor replay_route.py (`scripts/eventbus/replay_route.py`; REQ-001)
   - [x] Refactor retention.py (`scripts/eventbus/retention.py`; REQ-001)
   - [x] Refactor route_helpers.py (`scripts/eventbus/route_helpers.py`; REQ-001)
   - [x] Refactor subscribe_route.py (`scripts/eventbus/subscribe_route.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/eventbus -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212825_01_scripts_eventbus_ack_route.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_02_scripts_eventbus_admin_route.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_03_scripts_eventbus_app.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_04_scripts_eventbus_auth.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_05_scripts_eventbus_authz_ttl.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_06_scripts_eventbus_broker.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_07_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_08_scripts_eventbus_delivery_repo.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_09_scripts_eventbus_dlq.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_10_scripts_eventbus_health_route.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_11_scripts_eventbus_publish_route.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_12_scripts_eventbus_replay_route.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_13_scripts_eventbus_retention.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_14_scripts_eventbus_route_helpers.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212825_15_scripts_eventbus_subscribe_route.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205532_r2eb001_eventbus-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212823
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/eventbus/ack_route.py`, `scripts/eventbus/admin_route.py`, `scripts/eventbus/app.py`, `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/broker.py`, `scripts/eventbus/config.py`, `scripts/eventbus/delivery_repo.py`, `scripts/eventbus/dlq.py`, `scripts/eventbus/health_route.py`, `scripts/eventbus/publish_route.py`, `scripts/eventbus/replay_route.py`, `scripts/eventbus/retention.py`, `scripts/eventbus/route_helpers.py`, `scripts/eventbus/subscribe_route.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/ack_route.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/admin_route.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/app.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/authz_ttl.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/broker.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/delivery_repo.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/dlq.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/health_route.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/publish_route.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/replay_route.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/retention.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/route_helpers.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/subscribe_route.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212825 -->
