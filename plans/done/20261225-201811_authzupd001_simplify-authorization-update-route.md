## Goal
- Remove the multi-field scaffolding from `update_topics_authorization()`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: TTL handling, decommission route and authorization rules.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
A one-key dict, a flag and a counts dict hide one no-op decision in a security-relevant route.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Compare the one field, return early for the no-op, pass it to `dataclasses.replace()`.

## Requirements
- `REQ-001`: A test pins the changed count and audit detail for an update that adds and removes consumers, passing on the old code.
- `REQ-002`: Response fields, status codes, validation order, audit record and publish race handling are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/eventbus/test_admin_topics_authorization.py` | Modify: add the pinning test before the route changes. | No test covers a changed count above 1. | `REQ-001` | `consumer_authorization:1;persistent:false` (checked in Step 2) | itself | Verified |
| `scripts/eventbus/admin_route.py` | Modify: replace `replacements`, `changed` and `counts` with the single field and count. | Generic shape hides the no-op decision. | `REQ-002` | `scripts/eventbus/admin_route.py` `update_topics_authorization` (checked in Step 2) | `tests/eventbus/test_admin_topics_authorization.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authorization-grant-lifetime.md` | Audit detail form. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The new test passes on the old and the new code.
- `AC-2` (`REQ-002`): The existing assertions of the authorization tests pass unmodified.

## Tests
`uv run pytest tests/eventbus -q` (`REQ-001`).

## Documentation Impact
N/A: behavior is unchanged.

## Assumptions
- The route replaces `consumer_authorization` only.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/eventbus/test_admin_topics_authorization.py` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `scripts/eventbus/admin_route.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Keep the dictionary inequality as the no-op test and `_changed_count()` for the count.

## Implementation steps
1. **Phase 1: test_admin_topics_authorization.py**
   - [ ] Update `tests/eventbus/test_admin_topics_authorization.py` as its target row states (`REQ-001`)
2. **Phase 2: admin_route.py**
   - [ ] Update `scripts/eventbus/admin_route.py` as its target row states (`REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/eventbus/test_admin_topics_authorization.py` | Unit | `uv run pytest tests/eventbus -q` | pass | Passing before the change (CI state of HEAD) |

## Risks
- **Risk**: A check is reordered or weakened. → **Mitigation**: Only the block after the generation comparison changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `test_admin_topics_authorization.py` | Completed | — | 20261225-202048 |  |
| 2 | Update `admin_route.py` | Completed | — | 20261225-202048 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-201817_01_tests_eventbus_test_admin_topics_authorization.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-201817_02_scripts_eventbus_admin_route.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170232_authzupd001_simplify-authorization-update-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-201811
- **Evidence revision**: 14e7a35f2346dbdab6486aed9acd344820ea237f
- **Related target files**: `tests/eventbus/test_admin_topics_authorization.py`, `scripts/eventbus/admin_route.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `tests/eventbus/test_admin_topics_authorization.py` | 1 | AC-1 | `tests/eventbus/test_admin_topics_authorization.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/admin_route.py` | 2 | AC-2 | `tests/eventbus/test_admin_topics_authorization.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-201817 -->
