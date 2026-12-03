## Goal

Assert the health body carries the capacity level and reason code through the shared mapping, so the producer and the consumer of the contract agree on the new code (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/test_health_response.py`.
- This row is a test target in its own right, not a companion, because no Plan row names it as its test file.

## Assumptions
- The existing shape tests already assert that a supplied capability map adds the version-1 block and that a reason code outside the vocabulary raises; the new cases extend that shape rather than replace it.

## Design decisions
- Cases follow the existing class style of this file, one class per emitted shape, so the capacity cases read as part of the same contract test.
- The assertions name the mapping outcome, not a threshold value: no numeric threshold appears in the test, so the unconfirmed values (UNK-01) are not encoded here.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 36 and 37 |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
