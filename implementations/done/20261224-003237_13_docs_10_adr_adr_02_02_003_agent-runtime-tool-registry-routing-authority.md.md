## Goal
- Modify: replace the `check_readiness()` citation with `check_service_health()`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`.

## Assumptions
- `rg check_readiness docs` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
### Procedure
- Modify: replace the `check_readiness()` citation with `check_service_health()`.
### Method
- Direct edit of the file.
### Details
- `REQ-003`: ADR citations, the registry manifest, and the generated reference name only existing functions.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `uv run python tools/generate_reference_table.py --check` passes and `rg -n check_readiness docs registry` finds nothing.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261223-234329_agentboot001_single-startup-readiness-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-000716_agentboot001_single-startup-readiness-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003237
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
