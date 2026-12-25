# Implementation: scripts/mcp_servers/mdq/mdq_models.py

Source plan: `plans/20261226-012600_mdqcfg001_apply-configured-mdq-grep.md`

## Goal
`REQ-001`: default four request fields to None and update descriptions.

## Scope
**In:**
- Default four request fields to None and update descriptions.

**Out:**
- Shipped values and the other request defaults.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- Owner decision (recommended option): `max_depth` is a cap as well as the default.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/mcp_servers/mdq/mdq_models.py`

### Procedure
1. Default four request fields to None and update descriptions.

### Method
Edit in place.

### Details
Follow the Requirement text.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_config_defaults.py` (new)
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Compatibility considerations
N/A: small row.

## Security considerations
N/A: small row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for `REQ-001` hold.

## Out of Scope
- Shipped values and the other request defaults.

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
- **Source issue**: issues/20261226-010724_mdqcfg001_apply-configured-mdq-grep.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-012600_mdqcfg001_apply-configured-mdq-grep.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-012607
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`, `tests/mcp_servers/mdq/test_mdq_config_defaults.py`
