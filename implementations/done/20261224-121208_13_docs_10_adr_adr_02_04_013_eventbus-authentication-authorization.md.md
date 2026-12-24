## Goal
- Modify: state the per-consumer credential rule, after owner approval.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`.

## Assumptions
- Decision Details 1 and 6 (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
### Procedure
- Modify: state the per-consumer credential rule, after owner approval.
### Method
- Direct edit of the file.
### Details
- `REQ-004`: ADR-013, eventbus_07, and the shipped config comments state the binding rule.
- Design (from the Plan): New optional key `consumer_tokens` (table: consumer_id -> token, `${ENV:}` allowed). Each token yields a CONSUMER principal holding only that consumer's topic grants. `consumer_token` stays valid only while `consumer_authorization` names at most one consumer_id; otherwise the principal-map build raises `SharedConsumerTokenError(ValueError)`, which fails startup; the admin route catches only that class (any other build error stays 500), which and makes the runtime admin update answer 422 and keep the generation in force. The duplicate-token guard, the deploy preflight, and `repr=False` cover the new tokens. ADR-013 Decision Details 1 and 6 name the credential shape, so their text changes only with the owner's approval recorded in the ADR.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The documents describe `consumer_tokens` and the single-consumer limit of `consumer_token`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-180000 | 20261224-180000 | Waiting for the owner's approval of the ADR-013 wording; the code already enforces the rule Owner approved the wording on 2026-12-24 |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-180000 | 20261224-180000 |  |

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
- **Source issue**: issues/20261224-115021_ebauthz001_bind-consumer-credential-identity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120152_ebauthz001_bind-consumer-credential-identity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121208
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
