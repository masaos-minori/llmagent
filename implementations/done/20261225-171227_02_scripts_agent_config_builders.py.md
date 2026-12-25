## Goal
Drop the special case (REQ-001).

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
`scripts/agent/config_builders.py`
### Procedure
Delete `messages` from `_PAYLOAD_AGENT_FIELDS` and the `messages is not rendered` sentence in the `agent_config_payload` docstring.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent/test_config_builders.py`.

## Completion criteria
No `messages` mention remains.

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
- **Requirement ID**: `REQ-001`; AC-1
- **Source issue**: issues/20261225-164420_msgrole001_remove-unused-messagerole-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-171220_msgrole001_remove-unused-messagerole-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-171227
- **Related target files**: `scripts/agent/config_builders.py`
