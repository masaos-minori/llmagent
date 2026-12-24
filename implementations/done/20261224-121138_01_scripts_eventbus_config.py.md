## Goal
- Modify: set `repr=False` on the six token fields.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/eventbus/config.py`, with its companion tests.

## Assumptions
- `EventBusConfig` token fields (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/eventbus/config.py`
### Procedure
- Modify: set `repr=False` on the six token fields.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The repr of `EventBusConfig` contains no token value.
- Design (from the Plan): `field(default="", repr=False)` on the six token fields of `EventBusConfig`, and `field(repr=False)` on `AuthzGeneration.principals`, whose keys are the raw tokens. Equality and construction are unchanged.

### Companion test files
- `tests/eventbus/test_eventbus_config.py`
  - Procedure: Modify: add the config repr test.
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
- A test builds a config with distinct token values and finds none in `repr`.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-115024_ebsecret001_keep-tokens-out-repr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120145_ebsecret001_keep-tokens-out-repr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121138
- **Related target files**: `scripts/eventbus/config.py`, `tests/eventbus/test_eventbus_config.py`
