## Goal
Remove break_flag from the helper.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- Exhaustion keeps stage "" (issue recommendation: changing it alters intent-state handling in the agent, so it is excluded).

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/shared/http_transport.py`
### Procedure
Remove break_flag from the helper.
### Method
Direct edit.
### Details
REQ-001: `break_flag` is gone and a failed call's `TransportError.__cause__` is the httpx or ValueError exception; message text and stage values are unchanged.

## Compatibility considerations
Tracebacks now report the cause as direct cause instead of implicit context.

## Security considerations
Fail-closed write handling (ADR-004) is untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- The stage value on retry exhaustion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-231208 | 20261225-231208 |  |
| 2 | Run the validation | Completed | 20261225-231208 | 20261225-231208 |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-211414_httperr001_simplify-transport-error-raising.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-231112_httperr001_simplify-transport-error-raising.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-231119
- **Related target files**: `scripts/shared/http_transport.py`
