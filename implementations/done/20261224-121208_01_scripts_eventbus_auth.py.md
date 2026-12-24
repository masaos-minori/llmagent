## Goal
- Modify: build one principal per consumer credential and reject the shared credential for several consumers.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/eventbus/auth.py`, with its companion tests.

## Assumptions
- `_build_principal_map` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/eventbus/auth.py`
### Procedure
- Modify: build one principal per consumer credential and reject the shared credential for several consumers.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: With two consumers in the map, neither credential can subscribe, ACK, or NACK as the other (403).
- `REQ-002`: A shared `consumer_token` with two or more consumers fails startup, and an admin update that would create that state answers 422 and publishes nothing.
- Design (from the Plan): New optional key `consumer_tokens` (new) (table: consumer_id -> token, `${ENV:}` allowed). Each token yields a CONSUMER principal holding only that consumer's topic grants. `consumer_token` stays valid only while `consumer_authorization` names at most one consumer_id; otherwise the principal-map build raises `SharedConsumerTokenError(ValueError)`, which fails startup; the admin route catches only that class (any other build error stays 500), which and makes the runtime admin update answer 422 and keep the generation in force. The duplicate-token guard, the deploy preflight, and `repr=False` cover the new tokens. ADR-013 Decision Details 1 and 6 name the credential shape, so their text changes only with the owner's approval recorded in the ADR.

### Companion test files
- `tests/eventbus/test_eventbus_consumer_authorization.py`
  - Procedure: Modify: add the two-consumer and refusal cases.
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
- A two-consumer test gets 403 for every cross-consumer call.
- Startup and admin-update tests cover the refusal.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115021_ebauthz001_bind-consumer-credential-identity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120152_ebauthz001_bind-consumer-credential-identity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121208
- **Related target files**: `scripts/eventbus/auth.py`, `tests/eventbus/test_eventbus_consumer_authorization.py`
