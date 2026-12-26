## Goal
Make the deployment document match the binary-only deployment.

## Scope
**Release unit**: N/A: not part of a release unit
- `docs/90_deployment/deployment_01_deployment.md` only, for `REQ-004` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`
### Procedure
Edit section 2.2, the startup supplement, and section 2.6.
### Method
Correct the outdated sentences.
### Details
- Remove the requirement of the deployed `scripts/` and the sentence that `scripts/` stays deployed.
- State thirteen tracked binaries, the strict default with `DEPLOY_STRICT_BINARIES=0` opt-out, and the build order for a first deployment and an update.

## Compatibility considerations
N/A: no public contract; deployment tooling; see the Plan Risks

## Security considerations
N/A: no input or secret is handled

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/run_validation_gates.py`.

## Completion criteria
- No statement says production runs from `scripts/`.

## Out of Scope
- Every other file; running a build or a deployment on the host.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-155946 | 20261226-155946 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-155946 | 20261226-155946 |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261226-113129_flowfix003_deploy-completion-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-154811_flowfix003_deploy-completion-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-154828
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
