## Goal
- Return named results from the session consistency collectors.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Check rules and the fingerprint gate.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Positional tuples and aliases.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Define frozen `_CanonicalRelations` and `_CanonicalValues` whose field names equal the report fields, with zero defaults; pass `**asdict(...)` to the report. Use the shared vocabularies directly and build placeholders from their length (`# nosec B608`: only `?` is interpolated).

## Requirements
- `REQ-001`: No tuple of more than two values is unpacked and no alias remains.
- `REQ-002`: Report fields, queries, error isolation and messages are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/session_consistency.py` | Modify: add the result types, remove aliases, generate placeholders. | Positional results type-check when swapped. | `REQ-001`, `REQ-002` | `_check_canonical_relations`, `_check_canonical_values` (checked in Step 2) | `tests/db/test_session_consistency.py` | Verified |
| `tests/db/test_session_consistency.py` | Modify: drop the alias imports and alias tests; assert the enum values of the shared tuples. | Imports removed names. | `REQ-001`, `REQ-002` | `test_db_tuples_equal_the_shared_contract_home` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/models.py` | Report field names. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The alias `rg` returns nothing.
- `AC-2` (`REQ-002`): `tests/db` passes.

## Tests
`uv run pytest tests/db -q` (`REQ-001`, `REQ-002`).

## Documentation Impact
N/A: no document states the changed internals.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/session_consistency.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/db/test_session_consistency.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Define frozen `_CanonicalRelations` and `_CanonicalValues` whose field names equal the report fields, with zero defaults; pass `**asdict(...)` to the report. Use the shared vocabularies directly and build placeholders from their length (`# nosec B608`: only `?` is interpolated).

## Implementation steps
1. **Phase 1: session_consistency.py**
   - [ ] Update `scripts/db/session_consistency.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_session_consistency.py**
   - [ ] Update `tests/db/test_session_consistency.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/session_consistency.py` | Unit | `uv run pytest tests/db -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A counter maps to the wrong field. → **Mitigation**: Field names equal report names; per-counter tests exist.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `session_consistency.py` | Completed | — | 20261225-192831 |  |
| 2 | Update `test_session_consistency.py` | Completed | — | 20261225-192831 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-192725_01_scripts_db_session_consistency.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165433_dbsess001_return-named-results-from.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-192718
- **Evidence revision**: 0b1e9611ead4a925d5f2a06acc17eb21254dac8b
- **Related target files**: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/db/session_consistency.py` | 1 | AC-1 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/db/session_consistency.py` | 1 | AC-2 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/db/test_session_consistency.py` | 2 | AC-1 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/db/test_session_consistency.py` | 2 | AC-2 | `tests/db/test_session_consistency.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-192725 -->
