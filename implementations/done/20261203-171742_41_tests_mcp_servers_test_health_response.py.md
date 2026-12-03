## Goal

Assert the health body carries the capacity level and reason code through the shared mapping, so the producer and the consumer of the contract agree on the new code (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/test_health_response.py`.
- Correction on how this row is reached: the plan names this file as the test for `scripts/mcp_servers/health_response.py` (plan target-table row 37, `plans/done/20261203-155954_amem006_sqlite-capacity-policies.md:180`), so it is that row's companion, and row 41 is the row that carries the test work for it. It is not an unnamed file.

## Assumptions
- The existing shape tests already assert that a supplied capability map adds the version-1 block and that a reason code outside the vocabulary raises; the new cases extend that shape rather than replace it.

## Design decisions
- Cases follow the existing class style of this file, one class per emitted shape, so the capacity cases read as part of the same contract test.
- The assertions name the mapping outcome, not a threshold value: no numeric threshold appears in the test, so the unconfirmed values (UNK-01) are not encoded here.
- Correction on what "the body carries the capacity level" can mean: the body has no level key, so the level is asserted through the two contract axes the mapping writes — the capability entry and the reason list. One case calls the mapping function itself (`capability_state_for_level()`, added by plan row 37), and one case asserts the round trip: the same entry through the builder is read back by `parse_health_body()`, which is what makes producer and consumer agree on the code.
- Correction on the warning level: the closed vocabulary has one capacity code and it names the critical condition, so the warning case asserts `degraded` with no reason code rather than a code.
- Correction on the top-level status: `status` and `ready` are derived from `deps` and the posture, not from a capability entry, so the cases cannot assert that a level makes the top-level status degraded. One case pins the consequence of that: with green dependencies the body still reports `ok` while the capability entry reports `degraded`.
- Correction on the readiness reference below: the readiness predicate is `HealthChecker.is_ready()`, an Agent-layer static method at `scripts/agent/http_lifecycle_health_checker.py:117`; `scripts/agent/services/mcp_health.py` classifies the gate that predicate produces. Both stay out of this file.

## Alternatives considered
- Asserting the readiness decision in this file — rejected: readiness is classified in `scripts/agent/services/mcp_health.py` and is tested by `tests/agent/test_mcp_health_posture.py` (Plan row 43).

## Implementation
### Target file
`tests/mcp_servers/test_health_response.py`
### Procedure
- Add a class for the capacity mapping: a capability state with the capacity reason code appears in the body, and the reason list carries it.
- Add a case that a `None` level adds no reason code, so an unconfigured metric stays unreported.
### Method
- Reuse the existing body-building helper style in this file; no new fixture.
### Details
- The legacy-shape case must keep passing: a body without capabilities carries no reason field.

## Compatibility considerations
- Existing cases are unchanged; the additions only extend the assertions.
- The pinned reason-code set is asserted by `tests/shared/test_mcp_health_contract.py` (Plan row 40), so this file does not re-pin it.

## Security considerations
- Tests only; no runtime behavior.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_health_response.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity-critical level reaches the body through the shared mapping, and an unconfigured level reports nothing (AC-3).

## Out of Scope
- The mapping implementation, the reason-code vocabulary, and the readiness classification.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | TestCapacityCapabilityMapping added with 5 cases: critical maps to degraded with the capacity code; warning reports degraded with no code (the closed vocabulary has one capacity code and it names critical); an unconfigured level reports ok with no code; the round trip through the builder is read back by the contract parser; and the top-level status stays ok because status and ready are derived from deps and the posture, not from a capability entry. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-04 | 2026-12-04 | tests/mcp_servers/test_health_response.py reports 24 passed (19 existing, 5 new). No numeric threshold appears in the assertions, so UNK-01 is not encoded. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | ruff passes on the file; check_test_taxonomy (file already baselined), generate_reference_table --check, lint-imports (10 kept) and the validation gates pass. mypy CI scope does not cover tests/, so the file was checked by ruff only. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 2026-12-04 | — | documentation is Plan row 48; docs are updated only where docs/00_index.md maps the task, and this row is a test file. |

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
- **Related target files**: `tests/mcp_servers/test_health_response.py`
