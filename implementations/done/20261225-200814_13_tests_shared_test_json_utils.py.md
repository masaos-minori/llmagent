## Goal
Delete `scripts/eventbus/json_utils.py` and use `shared.json_utils`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add the `option=None` output and the bounded current-time assertions.

## Assumptions
N/A: none

## Design decisions
- Use the shared owner; do not change serialization options.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`tests/shared/test_json_utils.py`
### Procedure
Modify: add the `option=None` output and the bounded current-time assertions.
### Method
Edit in place; no behavior change.
### Details
Keeps coverage the deleted test held.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no security impact.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/eventbus tests/shared -q`, ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
A before-and-after comparison of `dumps` and timestamp output shows identical bytes.

## Out of Scope
The `orjson` call in `route_helpers.py` and stored timestamp formats.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-201159 | 20261225-201159 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-201159 | 20261225-201159 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-201159 | 20261225-201159 | Implemented and verified |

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
- **Source issue**: issues/20261225-170231_ebjson001_replace-eventbus-json-utils.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200808_ebjson001_replace-eventbus-json-utils.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-200814
- **Related target files**: `tests/shared/test_json_utils.py`
