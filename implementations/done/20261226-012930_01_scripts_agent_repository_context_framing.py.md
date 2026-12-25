# Implementation: scripts/agent/repository_context/framing.py

Source plan: `plans/20261226-012925_rcchatml001_neutralize-chatml-control-tokens.md`

## Goal
`REQ-001`: neutralize any `<|name|>` token, including nested ones.

## Scope
**In:**
- Neutralize any `<|name|>` token, including nested ones.

**Out:**
- Non `<|...|>` token families, zero-width look-alikes, tool results.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- Owner decision (recommended option): cover the `<|...|>` family only; other families stay `Needs confirmation`.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/agent/repository_context/framing.py`

### Procedure
1. Neutralize any `<|name|>` token, including nested ones.

### Method
Edit in place.

### Details
Follow the Requirement text.

### Companion test files
- `tests/agent/repository_context/test_framing.py`
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/agent/repository_context -q -n logical`.

## Compatibility considerations
N/A: small row.

## Security considerations
N/A: small row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/agent/repository_context -q -n logical` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for `REQ-001` hold.

## Out of Scope
- Non `<|...|>` token families, zero-width look-alikes, tool results.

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
- **Source issue**: issues/20261226-010724_rcchatml001_neutralize-chatml-control-tokens.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-012925_rcchatml001_neutralize-chatml-control-tokens.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-012930
- **Related target files**: `scripts/agent/repository_context/framing.py`, `tests/agent/repository_context/test_framing.py`
