## Goal
- Define the eventbus token fields, grant-pair expansion, and denial response once.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Role model and grant semantics.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The token field list and the pair expansion are duplicated, four denial blocks repeat audit and raise, and some code is unreachable.

## Reason for Change
See the source Issue.

## Implementation Intent
Own the field list and pair expansion in config, add one denial helper in auth, delete dead code.

## Requirements
- `REQ-001`: One token-field tuple and one pair-expansion function in config, used by every consumer; status codes, detail strings, audit fields and the baseline hash are unchanged.
- `REQ-002`: One helper performs audit plus 403 for the four denial blocks; resolve_principal returns the stored Principal; uuid is imported plainly and Request is not re-imported.
- `REQ-003`: The unreachable public-bind warning and the two stale noqa comments are removed from app; the bind check in config stays.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Define TOKEN_FIELD_NAMES and authorized_pairs. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/eventbus/config.py` `authorization_baseline_hash` (checked in Step 2) | `tests/eventbus/test_authz_definitions.py` | Verified |
| `scripts/eventbus/auth.py` | Use both definitions; add the denial helper; drop the rebuild and local import. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/eventbus/auth.py` `_reject_duplicate_tokens` (checked in Step 2) | `tests/eventbus/test_authz_definitions.py` | Verified |
| `scripts/eventbus/authz_ttl.py` | Use authorized_pairs. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/eventbus/authz_ttl.py` `sweep_expired_authorizations` (checked in Step 2) | `tests/eventbus/test_authz_definitions.py` | Verified |
| `scripts/eventbus/app.py` | Delete the unreachable warning branch and noqa comments. | REQ-003 requires it. | REQ-003 / AC-3 | `scripts/eventbus/app.py` `lifespan` (checked in Step 2) | `tests/eventbus/test_authz_definitions.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): One token-field tuple and one pair-expansion function in config, used by every consumer; status codes, detail strings, audit fields and the baseline hash are unchanged. `uv run pytest tests/eventbus -q` passes.
- `AC-2` (`REQ-002`): One helper performs audit plus 403 for the four denial blocks; resolve_principal returns the stored Principal; uuid is imported plainly and Request is not re-imported. `uv run pytest tests/eventbus -q` passes.
- `AC-3` (`REQ-003`): The unreachable public-bind warning and the two stale noqa comments are removed from app; the bind check in config stays. `uv run pytest tests/eventbus -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/eventbus -q`.
- `REQ-002`: `uv run pytest tests/eventbus -q`.
- `REQ-003`: `uv run pytest tests/eventbus -q`.

## Documentation Impact
Reference table only if its checker reports a new public symbol.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/auth.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/authz_ttl.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/app.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B.
- config owns both definitions because auth already imports config.
- The public-bind control is EventBusConfig._check_network plus the post-start socket check; the lifespan warning cannot run for a constructed config.
- Production principal maps derive each fingerprint from the map key, so returning the stored Principal is identical.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/eventbus/config.py`, `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/app.py` (REQ-001, REQ-002, REQ-003).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001, REQ-002, REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/eventbus -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: An authorization decision changes. → **Mitigation**: tests/eventbus/test_authz_definitions.py pinned the decisions before the change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-231021 | 20261225-231021 |  |
| 2 | Phase 2 | Completed | 20261225-231021 | 20261225-231021 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-230752_01_scripts_eventbus_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-230752_02_scripts_eventbus_auth.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-230752_03_scripts_eventbus_authz_ttl.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-230752_04_scripts_eventbus_app.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211414_ebauth001_single-source-eventbus-auth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-230745
- **Evidence revision**: 0a59f4066a2c0df97cf35ac6217a44481d50ce05
- **Related target files**: `scripts/eventbus/config.py`, `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/app.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | `tests/eventbus/test_authz_definitions.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-1 | `tests/eventbus/test_authz_definitions.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-2 | `tests/eventbus/test_authz_definitions.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/authz_ttl.py` | 1 | AC-1 | `tests/eventbus/test_authz_definitions.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/eventbus/app.py` | 1 | AC-3 | `tests/eventbus/test_authz_definitions.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-230752 -->
