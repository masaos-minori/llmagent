## Goal
- Modify: define the three `_DEFAULT_*` lists in the module and remove the `agent.constants` import.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/config_dataclasses.py`.

## Assumptions
- `from agent.constants import` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`
### Procedure
- Modify: define the three `_DEFAULT_*` lists in the module and remove the `agent.constants` import.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The three `_DEFAULT_*` tables live in `config_dataclasses.py` with unchanged values and `agent/constants.py` is deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Config tests and `uv run lint-imports` pass and `rg -n 'agent\.constants' scripts tests` finds nothing.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-234332_agentboot004_merge-agent-constants-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-000735_agentboot004_merge-agent-constants-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003327
- **Related target files**: `scripts/agent/config_dataclasses.py`
