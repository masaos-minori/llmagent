## Goal
Delete `scripts/eventbus/json_utils.py` and use `shared.json_utils`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: name `shared/json_utils.py` in the timestamp note.

## Assumptions
N/A: none

## Design decisions
- Use the shared owner; do not change serialization options.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`docs/41_db/db_02_architecture_and_schema-schema-reference.md`
### Procedure
Modify: name `shared/json_utils.py` in the timestamp note.
### Method
Edit in place; no behavior change.
### Details
Names the deleted module.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no security impact.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`uv run python tools/generate_reference_table.py --check` passes for the EventBus reference.

## Out of Scope
The `orjson` call in `route_helpers.py` and stored timestamp formats.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-201159 | 20261225-201159 | Implemented and verified |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-201159 | 20261225-201159 | Implemented and verified |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261225-170231_ebjson001_replace-eventbus-json-utils.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200808_ebjson001_replace-eventbus-json-utils.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-200814
- **Related target files**: `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
