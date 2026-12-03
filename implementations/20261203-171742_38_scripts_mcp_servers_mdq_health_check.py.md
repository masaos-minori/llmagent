## Goal

Report the `mdq.sqlite` level in the health body for the process that owns it, through the capability state and reason code already composed here (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/mdq/health_check.py`. The reason code it writes is defined by Plan row 36.

## Assumptions
- This module reports the level the process already has; it does not measure and does not read another process's configuration.
- `details` carries only non-sensitive state today, so the capacity reporting goes through the capability state and reason code, not through a measured value.

## Design decisions
- The level joins the readiness decision at the capability mapping, because this module is the mdq reporting point and the condition-to-state mapping is already here.
- A capacity-critical store must produce the degraded state with the capacity reason code, so the state and the code are written together; a condition that does not block readiness keeps reporting no reason code.
- No measured number is added to `details`: the existing rule that no path or count is carried stays, so only the level is reported.

## Alternatives considered
- Reporting the level as a `details` entry — rejected: `details` is non-sensitive state and a measured size would widen what the body exposes; the closed vocabularies are the contract surface.
- Deciding readiness here for the whole Agent — rejected: readiness for the Agent's own store is `scripts/agent/services/mcp_health.py` (Plan row 39), and each process reports only its own store.

## Implementation
### Target file
`scripts/mcp_servers/mdq/health_check.py`
### Procedure
- Add the capacity branch to the condition-to-state mapping so a critical level for `mdq.sqlite` produces the degraded state with the capacity reason code.
- Read the level from the shared revalidation tracker for this process's store.
### Method
- Reuse `CapabilityState` and the contract constants; `_health_response()` already derives the reason list from the capability states, so no new aggregation is added.
### Details
- An unconfigured metric assigns no level, so the existing condition mapping is unchanged for a store with no thresholds.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_health_posture.py`
  - Procedure: add a case that a critical level for `mdq.sqlite` produces the degraded state with the capacity reason code, and that no measured value appears in `details`.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py` reports the new case passing.

## Compatibility considerations
- This module is the health endpoint for the mdq server; the existing cases that pin the condition-to-state mapping must keep passing, since only the capacity branch is new.
- The readiness condition reported for other causes is unchanged.

## Security considerations
- No new trust boundary; the body reports a level computed by the owning process. No path, count, or measured value is exposed.

## Rollback considerations
- Revert the commit; the reason code it writes is defined by Plan row 36 and must be reverted together.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity-critical `mdq.sqlite` is reported as degraded with the capacity reason code for the mdq process, and no capacity-critical store is reported as normally available (AC-3).

## Out of Scope
- The reason-code vocabulary, the level classification, the store measurement, and the Agent-side readiness decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1 and 36 |
| 2 | Add or update tests per Validation plan (companion `tests/mcp_servers/mdq/test_mdq_health_posture.py`) | Pending | — | — | — |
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
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`
