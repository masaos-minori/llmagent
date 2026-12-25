## Goal
Stop accepting the keys (REQ-001, REQ-002).

## Scope
**Release unit**: remove-message-role

## Assumptions
- The Plan evidence still matches the source.

## Design decisions
- Delete or simplify only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/production_config_validator.py`
### Procedure
Delete the `MessageRoleConfig` import and list entry in `_get_valid_production_keys`.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/test_production_config_validator.py`
  - Procedure: Add a parametrized test that `allowed_roles` and `messages` are reported as unknown keys.
  - Validation: It passes.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent/test_production_config_validator.py`.

## Completion criteria
Both keys are unknown.

## Out of Scope
Making session message roles configurable; `SessionMessageRepository._DEFAULT_VALID_ROLES`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-171433 | 20261225-171433 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-171433 | 20261225-171433 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`; AC-2
- **Source issue**: issues/20261225-164420_msgrole001_remove-unused-messagerole-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-171220_msgrole001_remove-unused-messagerole-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-171227
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`
