## Goal
Use both definitions; add the denial helper; drop the rebuild and local import.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- config owns both definitions because auth already imports config.
- The public-bind control is EventBusConfig._check_network plus the post-start socket check; the lifespan warning cannot run for a constructed config.
- Production principal maps derive each fingerprint from the map key, so returning the stored Principal is identical.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/eventbus/auth.py`
### Procedure
Use both definitions; add the denial helper; drop the rebuild and local import.
### Method
Direct edit.
### Details
REQ-001: One token-field tuple and one pair-expansion function in config, used by every consumer; status codes, detail strings, audit fields and the baseline hash are unchanged.
REQ-002: One helper performs audit plus 403 for the four denial blocks; resolve_principal returns the stored Principal; uuid is imported plainly and Request is not re-imported.

## Compatibility considerations
N/A: decisions, messages, and hash are unchanged.

## Security considerations
No control is removed: non-loopback hosts are still rejected by EventBusConfig.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Role model and grant semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-231021 | 20261225-231021 |  |
| 2 | Run the validation | Completed | 20261225-231021 | 20261225-231021 |  |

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
- **Source issue**: issues/20261225-211414_ebauth001_single-source-eventbus-auth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-230745_ebauth001_single-source-eventbus-auth.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230752
- **Related target files**: `scripts/eventbus/auth.py`
