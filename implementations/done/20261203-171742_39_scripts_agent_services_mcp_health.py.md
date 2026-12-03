## Goal

Map a capacity `critical` level to `ready = false` for the process that owns the store, so readiness reporting reflects the level without changing the gate semantics (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/services/mcp_health.py`. The reason-code vocabulary is Plan row 36; the level itself is produced by Plan rows 1 and 18.

## Assumptions
- The readiness decision for a parsed report stays the shared predicate's (`HealthChecker.is_ready`), so this module maps the level only where it already decides readiness for its own store.
- A level of `None` (unconfigured metric) does not change readiness: readiness is only affected by an assigned `critical`.
- Correction on the predicate: `HealthChecker.is_ready()` is an Agent-layer static method in `scripts/agent/http_lifecycle_health_checker.py:117`, not a shared definition. `shared.mcp_health_contract` defines the body and the closed vocabularies, not a readiness rule, so this row cannot extend the predicate without writing a second rule, which this document itself rejects.
- Correction on what this module can read: it decides readiness from a report another process produced. It owns no store, and no plan row constructs a revalidation tracker for the Agent process (the only construction in the repository is `scripts/db/maintenance.py:746`), so there is no in-process level here to read. The level reaches this module only as the capability state the producer wrote.

## Design decisions
- No new `ServerFailureClass` value is added: an accepted, validated posture that is not ready is already classified Availability, and adding a capacity class would change `_is_fatal_gate()` and the fail-open/fail-closed behavior that this Plan leaves unchanged.
- The mapping applies to the owning process only, so a server that reports another process's store cannot make this process not ready.
- `classify_capabilities()` keeps calling the shared predicate instead of a local copy, so the capacity case is expressed through the capability state the producer writes, not through a second readiness rule.
- Correction on what the row has to change: no code change is needed in `scripts/agent/services/mcp_health.py`. The outcome the row asks for already follows from two existing pieces — the producer mapping (Plan row 37) reports `degraded` for a critical level, and `HealthChecker.is_ready()` requires the required capability to be `ok`, so a capacity-critical report already yields `ready = false`. Adding a capacity branch here would duplicate the predicate. The row is delivered as characterization tests that pin the outcome, the failure class, and the gate decision, so a later change that reclassifies capacity fails here rather than silently.
- Correction on where the ownership boundary is enforced: the consumer cannot tell which store a capability entry describes, so `required` cannot be qualified by store ownership at this layer. The boundary is enforced on the producer side, where each process reports only its own store (Plan rows 37 and 38). What this layer does decide, and what the test pins, is that only the capability the catalog names as `required_capability` can make a gate not ready, so a capacity code on an optional capability stays a warning.

## Alternatives considered
- Treating capacity `critical` as an Integrity failure — rejected: Integrity is a posture-acceptance condition in the existing fixed order, and reclassifying capacity would change which gates block startup.
- Copying the readiness predicate locally — rejected: the classification source is the shared contract, and a copy would diverge from it.

## Implementation
### Target file
`scripts/agent/services/mcp_health.py`
### Procedure
- No production change in this row: the readiness outcome already follows from the producer mapping (Plan row 37) plus `HealthChecker.is_ready()`, which requires `ok`. The row is executed as the characterization tests below.
- Leave `classify_server_failure()` and `_is_fatal_gate()` unchanged.
### Method
- The tests assert the outcome through the public functions of this module (`classify_capabilities()`, `classify_server_failure()`, `allowed_server_keys()`), not by importing a private helper, so they pin the behavior a caller depends on.
- The level is not read here: it arrives as the capability state the producer wrote. No test supplies a tracker, because none is constructed for this process.
### Details
- An unconfigured metric keeps the current behavior, so a store with no thresholds reports readiness as it does today.

### Companion test files
- `tests/agent/test_mcp_health_posture.py`
  - Procedure: add a case that a `critical` level for the Agent's own store makes `ready` false while the failure class and the gate decision stay as the existing classification produces them.
  - Validation: `uv run pytest tests/agent/test_mcp_health_posture.py` reports the new case passing.
  - Correction on the case shape: the test cannot express "the Agent's own store", because this module reads a report a producer wrote. The cases are: a report whose required capability is `degraded` with the capacity reason code is not readiness proof; the failure class for that gate stays Availability and the gate is not green, so `allowed_server_keys()` excludes it as it does for any non-ready gate; and the capacity code on an optional capability does not change readiness, which is the boundary this layer actually has.

## Compatibility considerations
- This module is a consumer of the shared contract, so the pinned reason-code test (Plan row 40) must gain the capacity code in the same phase. That update was made in the Plan row 36 cycle, which reports 13 passed in `tests/shared/test_mcp_health_contract.py`.
- Existing cases that pin the fixed classification order must keep passing; only the capacity readiness branch is new.
- Corrected evidence: the grimp graph reports production fan-in 3 for this module (`tools/scan_import_graph.py agent.services.mcp_health`), not 6 as the plan row states. The plan row's claim that a capacity branch is needed here is what the Assumptions correction above answers: no source change, tests only.
- One existing case name in the companion file, `test_readiness_decision_delegates_to_the_shared_helper`, calls `HealthChecker` the "shared helper". It is an Agent-layer class, so the name reads loosely; the name is left as it is because renaming an existing characterization case is outside this row.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | N/A | 2026-12-04 | — | No source change. The outcome already follows from the producer mapping (Plan row 37, which reports degraded for critical) plus HealthChecker.is_ready(), an Agent-layer predicate at scripts/agent/http_lifecycle_health_checker.py:117 that requires the required capability to be ok. Adding a capacity branch here would duplicate that predicate, which this document rejects. |
| 2 | Add or update tests per Validation plan (companion `tests/agent/test_mcp_health_posture.py`) | Completed | 2026-12-04 | 2026-12-04 | 3 characterization cases: a capacity-degraded required capability is not readiness proof; the failure class stays Availability and the gate is not green; the capacity code on an optional capability does not change readiness. Asserted through the public functions, no private helper imported. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | tests/agent/test_mcp_health_posture.py reports 71 passed (68 existing, 3 new); ruff and mypy pass on the module; check_test_taxonomy, generate_reference_table --check, lint-imports (10 kept) and the validation gates pass. Fan-in verified as 3, not the 6 the plan row states. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 2026-12-04 | — | documentation is Plan row 49; nothing to update in this row. |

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
