## Goal
- Stop passing URLs to `ServiceWarning`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the source Plan.

## Design decisions
- Behavior-preserving change; see the source Plan.

## Alternatives considered
N/A: small row

## Implementation
### Target file
`scripts/agent/services/mcp_health.py`

### Procedure
Remove `url=` at every construction, the `url` parameter of `_capability_warning` and `_posture_warning`, and the lookup in `_check_postures`.

### Method
Plain deletion.

### Details
No message string changes.

## Compatibility considerations
N/A: no external interface change

## Security considerations
N/A: no security control is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent` passes.

## Completion criteria
- The change above is applied and validation passes.

## Out of Scope
- Anything outside the named code location.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-180530 | 20261225-180530 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-180530 | 20261225-180530 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-180530 | 20261225-180530 |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-164715_svcwarnurl001_remove-the-unread-servicewarning.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-175718_svcwarnurl001_remove-the-unread-servicewarning.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-175921
- **Related target files**: `scripts/agent/services/mcp_health.py`
