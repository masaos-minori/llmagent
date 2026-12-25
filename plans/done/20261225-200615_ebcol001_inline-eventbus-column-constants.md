## Goal
- Write the EventBus column names directly in SQL and delete `scripts/eventbus/_constants.py`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Query logic and transaction boundaries.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Constants interpolated into static SQL need `# nosec B608` suppressions and hide the query text.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Replace each interpolation with the literal column name and remove the suppressions that become unnecessary.

## Requirements
- `REQ-001`: No module imports `eventbus._constants` and the module is deleted.
- `REQ-002`: The executed SQL text is identical, every value stays parameter-bound, and `# nosec B608` remains only where a fragment is still interpolated.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/delivery_repo.py` | Modify: inline the column names in SQL and row access. | Interpolates constants into static SQL. | `REQ-001`, `REQ-002` | `scripts/eventbus/delivery_repo.py` `_COL_DLQ_AT` (checked in Step 2) | AC-2 search | Verified |
| `scripts/eventbus/dlq_repo.py` | Modify: inline the column names in `redeliver_event()` SQL. | Interpolates constants into static SQL. | `REQ-001`, `REQ-002` | `scripts/eventbus/dlq_repo.py` `redeliver_event` (checked in Step 2) | AC-2 search | Verified |
| `scripts/eventbus/dlq.py` | Modify: inline the failure count column name. | Interpolates a constant into static SQL. | `REQ-001`, `REQ-002` | `scripts/eventbus/dlq.py` `SELECT MAX(` (checked in Step 2) | `tests/eventbus/test_eventbus_dlq.py` | Verified |
| `scripts/eventbus/_constants.py` | Delete: no user remains. | Holds only the inlined constants. | `REQ-001` | `rg -n _COL_ scripts` (checked in Step 2) | AC-1 search | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/schema.sql` | Column names; unchanged. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n '_COL_|eventbus._constants' scripts tests docs` returns no hit.
- `AC-2` (`REQ-002`): `uv run bandit -r scripts/eventbus -c pyproject.toml -ll` reports no new finding and `tests/eventbus` passes.

## Tests
`uv run pytest tests/eventbus -q` (`REQ-001`).

## Documentation Impact
N/A: no document names the module.

## Assumptions
- Implicitly concatenated literals produce the same SQL string as the former f-strings.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/delivery_repo.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/dlq_repo.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/dlq.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/eventbus/_constants.py` | Delete | Low | N/A | N/A | not applicable (rsynced) |

## Design
Mechanical replacement only.

## Implementation steps
1. **Phase 1: delivery_repo.py**
   - [ ] Update `scripts/eventbus/delivery_repo.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: dlq_repo.py**
   - [ ] Update `scripts/eventbus/dlq_repo.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: dlq.py**
   - [ ] Update `scripts/eventbus/dlq.py` as its target row states (`REQ-001`, `REQ-002`)
4. **Phase 4: _constants.py**
   - [ ] Update `scripts/eventbus/_constants.py` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/eventbus/delivery_repo.py` | Unit | `uv run pytest tests/eventbus -q` | pass | Passing before the change (CI state of HEAD) |

## Risks
- **Risk**: A literal is mistyped. → **Mitigation**: The SQL strings passed to SQLite are compared before and after by extracting them from the syntax tree.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `delivery_repo.py` | Completed | — | 20261225-200734 |  |
| 2 | Update `dlq_repo.py` | Completed | — | 20261225-200734 |  |
| 3 | Update `dlq.py` | Completed | — | 20261225-200734 |  |
| 4 | Update `_constants.py` | Completed | — | 20261225-200734 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-200622_01_scripts_eventbus_delivery_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-200622_02_scripts_eventbus_dlq_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-200622_03_scripts_eventbus_dlq.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-200622_04_scripts_eventbus__constants.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170230_ebcol001_inline-eventbus-column-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-200615
- **Evidence revision**: 43bc44435e3a1411a3ca616ee29e03d554de9cfc
- **Related target files**: `scripts/eventbus/delivery_repo.py`, `scripts/eventbus/dlq_repo.py`, `scripts/eventbus/dlq.py`, `scripts/eventbus/_constants.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/delivery_repo.py` | 1 | AC-1 | `AC-1` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/delivery_repo.py` | 1 | AC-2 | `AC-2` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/dlq_repo.py` | 2 | AC-1 | `AC-1` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/dlq_repo.py` | 2 | AC-2 | `AC-2` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/dlq.py` | 3 | AC-1 | `tests/eventbus/test_eventbus_dlq.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/eventbus/dlq.py` | 3 | AC-2 | `tests/eventbus/test_eventbus_dlq.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/eventbus/_constants.py` | 4 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-200622 -->
