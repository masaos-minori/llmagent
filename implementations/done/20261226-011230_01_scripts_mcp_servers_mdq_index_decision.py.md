# Implementation: scripts/mcp_servers/mdq/index_decision.py

Source plan: `plans/20261226-011220_mdqexist001_authorize-before-existence.md`

## Goal
`REQ-001`: authorize before the existence test in `_validated_indexable_path()`.

## Scope
**In:**
- Authorize before the existence test in `_validated_indexable_path()`.

**Out:**
- `allowed_dirs` semantics.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- A missing path inside the roots keeps its current answer.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/mcp_servers/mdq/index_decision.py`

### Procedure
1. Authorize before the existence test in `_validated_indexable_path()`.

### Method
Edit in place.

### Details
Follow the Requirement text.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_path_jail.py`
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
- `allowed_dirs` semantics.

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
- **Source issue**: issues/20261226-011101_mdqexist001_authorize-before-existence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-011220_mdqexist001_authorize-before-existence.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-011230
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `tests/mcp_servers/mdq/test_mdq_path_jail.py`
