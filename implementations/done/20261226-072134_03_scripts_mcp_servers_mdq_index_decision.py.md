# Implementation: scripts/mcp_servers/mdq/index_decision.py

Source plan: `plans/20261226-072040_mdqglob001_refresh-deletes-excluded-explicit.md`

## Goal
`REQ-001`: Refuse an excluded file in `_validated_indexable_path()` and add the lines to `planned_lines()`.

## Scope
**In:**
- Refuse an excluded file in `_validated_indexable_path()` and add the lines to `planned_lines()`.

**Out:**
- Glob matching syntax and `include_globs` behavior.

**Release unit**: mdq-exclusion

## Assumptions
1. The Plan's recorded owner decision applies.

## Design decisions
- Exclusion binds explicit paths; rows of excluded files are still purged.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/mcp_servers/mdq/index_decision.py`

### Procedure
1. Refuse an excluded file in `_validated_indexable_path()` and add the lines to `planned_lines()`.

### Method
Edit in place.

### Details
Follow REQ-001, REQ-003.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py`
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Compatibility considerations
N/A: covered by the Plan Risks.

## Security considerations
N/A: no authorization change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for REQ-001, REQ-003 hold.

## Out of Scope
- Glob matching syntax and `include_globs` behavior.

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
- **Source issue**: issues/20261226-011101_mdqglob001_refresh-deletes-excluded-explicit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-072040_mdqglob001_refresh-deletes-excluded-explicit.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-072134
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py`
