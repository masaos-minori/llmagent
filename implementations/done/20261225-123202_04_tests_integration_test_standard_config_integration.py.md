## Goal
Modify: give the sessions of the shipped-policy case messages.

## Scope
**Release unit**: activity-rule

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`tests/integration/test_standard_config_integration.py`
### Procedure
1. Modify: give the sessions of the shipped-policy case messages.
### Method
It expects 101 empty sessions to exceed the limit of 100.
### Details
- `REQ-002`: the count rule MUST rank and delete only sessions that have at least one message, newest activity first, equal activity deleting the lowest `session_id` first.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/integration/test_standard_config_integration.py -q`.

## Completion criteria
- `REQ-002` / `AC-2` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124357 | 20261225-124357 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124357 | 20261225-124357 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124357 | 20261225-124357 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124357 | 20261225-124357 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-211811_sess006_session-purge-activity-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-093230_sess006_session-purge-activity-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123202
- **Related target files**: `tests/integration/test_standard_config_integration.py`
