## Goal
- Modify: in `_check_service_readiness` call `check_service_health(ctx, gates=gates)` and add one fatal per `result.errors` entry with `remediation_for`, keeping the probe exception handler, and update the module docstring.

## Scope
**Release unit**: change
- One target file: `scripts/agent/startup_validation.py`, with its companion tests.

## Assumptions
- `_check_service_readiness` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/startup_validation.py`
### Procedure
- Modify: in `_check_service_readiness` call `check_service_health(ctx, gates=gates)` and add one fatal per `result.errors` entry with `remediation_for`, keeping the probe exception handler, and update the module docstring.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: Each readiness error becomes one `readiness` FATAL naming the service label and message, with the matching remediation; startup still aborts on required-service, Safety, and Integrity failures, and warnings are recorded as well.
- `REQ-002`: `check_readiness`, `HealthCheckResult.error_messages`, and the `gates=None` self-probe are removed and `gates` is required.

### Companion test files
- `tests/agent/test_startup_validation.py`
  - Procedure: Modify: patch `check_service_health` and add the required-service and Safety failure cases asserting one fatal per error with remediation.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/agent/shared/test_startup_validation_pipeline.py`
  - Procedure: Modify: patch `check_service_health` instead of `check_readiness` in every patch string.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- A test drives a required-service failure and a Safety failure through `check_services()` and finds one FATAL per error with label and remediation, and no discovery call.
- `rg -n 'check_readiness|error_messages\(' scripts tests` finds no match on `HealthCheckResult` or the wrapper, and mypy passes with required `gates`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-234329_agentboot001_single-startup-readiness-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-000716_agentboot001_single-startup-readiness-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003237
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py`
