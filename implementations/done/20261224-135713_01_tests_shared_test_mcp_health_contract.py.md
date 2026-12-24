## Goal
Add direct pins for `result_from_capability_state` and `prerequisites_from_report` (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Import block and two new classes after `TestAuditAvailabilityField`.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Consumer-side pins in `tests/agent/`: rejected in the Plan Design (the peers are pinned in the shared test home).

## Implementation
### Target file
`tests/shared/test_mcp_health_contract.py`

### Procedure
- Add `PREREQUISITE_STATUS_BY_STATE`, `prerequisites_from_report`, and `result_from_capability_state` to the `shared.mcp_health_contract` import block and `REASON_NOT_APPLICABLE` to the `shared.security.result_dto` block (alphabetical order).
- Add `TestResultFromCapabilityState`: a parametrized table over `PREREQUISITE_STATUS_BY_STATE`, the default code for a code-less entry (`REASON_OK` for ok, `REASON_CAPABILITY_UNAVAILABLE` otherwise), a named code kept, an unknown state `ValueError` naming the state, a code outside `SECURITY_REASON_CODES` `ValueError`, and an `ok` state with a non-ok code refused.
- Add `TestPrerequisitesFromReport`: multi-entry report, non-prerequisite name left out, audit field supply and no overwrite, the three `required_capability` outcomes, legacy body adds nothing, non-report refused, read-only mapping.

### Method
- Build every report with `parse_health_body`; read constants from the module; no `patch(`.

### Details
- The test code is appended at the end of the file; do not edit any existing test.
- Run the mutation check on the three branches and revert with `git checkout -- scripts/shared/mcp_health_contract.py`.

## Compatibility considerations
- Test-only change; production code and consumers are untouched.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_mcp_health_contract.py -q`
- `uv run pytest tests/shared -q`
- `uv run python tools/check_test_taxonomy.py`
- `uv run python tools/check_mock_patch_targets.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Both member names appear in the test file; each new pin fails under its mutation; no production file changed.

## Out of Scope
- The module under test and the consumer tests.

- `scripts/shared/mcp_health_contract.py` and its consumers; docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261224-111437_mcphealth001_health-contract-member-pins.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-132455_mcphealth001_health-contract-member-pins.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-135713
- **Related target files**: `tests/shared/test_mcp_health_contract.py`
