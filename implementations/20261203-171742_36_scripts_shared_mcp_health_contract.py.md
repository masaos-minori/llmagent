## Goal

Add the capacity reason code to the closed degraded reason-code vocabulary that both sides of the health contract read (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/mcp_health_contract.py`.

## Assumptions
- This module remains the only owner of health reason codes; the capacity code is added here rather than in a layer module.
- The set stays closed: an unknown code is rejected by `parse_health_body`, so the new code must be added to the set, not accepted as an arbitrary string.

## Design decisions
- One constant for the capacity code is added and included in `HEALTH_DEGRADED_REASON_CODES`, so the producer and the consumer read the same definition.
- No readiness logic is added here: the mapping from level to readiness lives in the health response and the Agent posture consumer (Plan rows 37 and 39).

## Alternatives considered
- Defining the capacity code in `scripts/mcp_servers/health_response.py` — rejected: that module is the mapping layer, and the closed vocabulary has one owner.

## Implementation
### Target file
`scripts/shared/mcp_health_contract.py`
### Procedure
- Add the capacity reason-code constant (new) and include it in `HEALTH_DEGRADED_REASON_CODES`.
### Method
- Follow the existing constant naming in this module, so the code reads as part of the same vocabulary.
### Details
- `_reason_codes` and `_capability_states` need no change: they already filter against the set.

### Companion test files
- `tests/shared/test_mcp_health_contract.py`
  - Procedure: add the capacity code to the assertion that pins the exact reason-code set.
  - Validation: `uv run pytest tests/shared/test_mcp_health_contract.py` reports the pinned set current.

## Compatibility considerations
- The module has 6 importers; adding one code to the closed set is additive, and the existing codes keep their behavior.
- The documentation of the closed vocabulary is updated by Plan row 48 in the same phase group.

## Security considerations
- No new boundary; the vocabulary only names a reason.

## Rollback considerations
- Revert the commit and the companion assertion together.

## Validation plan
- `uv run pytest tests/shared/test_mcp_health_contract.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- The closed set includes the capacity code on both sides, and a capacity-critical store cannot be reported without it (AC-3).

## Out of Scope
- The health-body mapping, the readiness classification, and the documentation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan row 1 |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_mcp_health_contract.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is Plan row 48 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/shared/mcp_health_contract.py`, `tests/shared/test_mcp_health_contract.py`
