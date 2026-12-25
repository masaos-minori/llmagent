# Implementation: scripts/shared/public_address.py

Source plan: `plans/20261226-013409_ssrfsite001_refuse-ipv6-site-local.md`

## Goal
`REQ-001`: refuse site-local IPv6 addresses.

## Scope
**In:**
- Refuse site-local IPv6 addresses.

**Out:**
- Allowlist behavior and DNS pinning.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- No per-caller checks.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/shared/public_address.py`

### Procedure
1. Refuse site-local IPv6 addresses.

### Method
Edit in place.

### Details
Follow the Requirement text.

### Companion test files
- `tests/shared/test_public_address.py`
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/shared/test_public_address.py tests/mcp_servers/test_address_policy.py -q`.

## Compatibility considerations
N/A: small row.

## Security considerations
N/A: small row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/shared/test_public_address.py tests/mcp_servers/test_address_policy.py -q` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for `REQ-001` hold.

## Out of Scope
- Allowlist behavior and DNS pinning.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the change | Completed |  |  |  |
| 2 | Add or update tests | Completed |  |  |  |
| 3 | Validate | Completed |  |  |  |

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
- **Source issue**: issues/20261226-010725_ssrfsite001_refuse-ipv6-site-local.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-013409_ssrfsite001_refuse-ipv6-site-local.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-013416
- **Related target files**: `scripts/shared/public_address.py`, `tests/shared/test_public_address.py`
