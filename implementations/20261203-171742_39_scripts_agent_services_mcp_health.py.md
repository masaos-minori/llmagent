## Goal

Map a capacity `critical` level to `ready = false` for the process that owns the store, so readiness reporting reflects the level without changing the gate semantics (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/services/mcp_health.py`. The reason-code vocabulary is Plan row 36; the level itself is produced by Plan rows 1 and 18.

## Assumptions
- The readiness decision for a parsed report stays the shared predicate's (`HealthChecker.is_ready`), so this module maps the level only where it already decides readiness for its own store.
- A level of `None` (unconfigured metric) does not change readiness: readiness is only affected by an assigned `critical`.

## Design decisions
- No new `ServerFailureClass` value is added: an accepted, validated posture that is not ready is already classified Availability, and adding a capacity class would change `_is_fatal_gate()` and the fail-open/fail-closed behavior that this Plan leaves unchanged.
- The mapping applies to the owning process only, so a server that reports another process's store cannot make this process not ready.
- `classify_capabilities()` keeps calling the shared predicate instead of a local copy, so the capacity case is expressed through the capability state the producer writes, not through a second readiness rule.

## Alternatives considered
- Treating capacity `critical` as an Integrity failure — rejected: Integrity is a posture-acceptance condition in the existing fixed order, and reclassifying capacity would change which gates block startup.
- Copying the readiness predicate locally — rejected: the classification source is the shared contract, and a copy would diverge from it.

## Implementation
### Target file
`scripts/agent/services/mcp_health.py`
### Procedure
- Add the capacity branch to the readiness decision so a `critical` level for this process's own store yields `ready = false` with the capacity reason code.
- Leave `classify_server_failure()` and `_is_fatal_gate()` unchanged.
### Method
- The level is read from the shared revalidation tracker for the store this process owns; the existing classification order is not reordered.
### Details
- An unconfigured metric keeps the current behavior, so a store with no thresholds reports readiness as it does today.

### Companion test files
- `tests/agent/test_mcp_health_posture.py`
  - Procedure: add a case that a `critical` level for the Agent's own store makes `ready` false while the failure class and the gate decision stay as the existing classification produces them.
  - Validation: `uv run pytest tests/agent/test_mcp_health_posture.py` reports the new case passing.

## Compatibility considerations
- This module is a consumer of the shared contract, so the pinned reason-code test (Plan row 40) must gain the capacity code in the same phase.
- Existing cases that pin the fixed classification order must keep passing; only the capacity readiness branch is new.

## Security considerations
- No new trust boundary; the module reads a level computed inside the same process.

## Rollback considerations
- Revert the commit; the reason code it reads is defined by Plan row 36.

## Validation plan
- `uv run pytest tests/agent/test_mcp_health_posture.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity-critical store owned by this process reports `ready = false` with the capacity reason code, and gate semantics are unchanged (AC-3).

## Out of Scope
- The reason-code vocabulary, the level classification, the store measurement, and the health-body composition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1, 18, 36 |
| 2 | Add or update tests per Validation plan (companion `tests/agent/test_mcp_health_posture.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is Plan row 49 |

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
- **Related target files**: `scripts/agent/services/mcp_health.py`, `tests/agent/test_mcp_health_posture.py`
